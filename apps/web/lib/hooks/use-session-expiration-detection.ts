import { useEffect, useRef, useState } from "react"
import { useQueryClient } from "@tanstack/react-query"

import { isUnauthorizedError, subscribeSessionExpired } from "@/lib/session-expiry"

/**
 * True once an authenticated call returns 401. The first detection cancels in-flight queries;
 * the caller unmounts the signed-in tree so polling and sockets stop.
 */
export function useSessionExpirationDetection() {
    const [isExpired, setIsExpired] = useState(false)
    const expiredRef = useRef(false)
    const queryClient = useQueryClient()

    useEffect(() => {
        const markExpired = () => {
            if (expiredRef.current) return
            expiredRef.current = true
            void queryClient.cancelQueries()
            setIsExpired(true)
        }
        const unsubscribeApi = subscribeSessionExpired(markExpired)
        // Query functions that call fetch directly report 401 only through the caches.
        const unsubscribeQueries = queryClient.getQueryCache().subscribe((event) => {
            if (
                event.type === "updated" &&
                event.action.type === "error" &&
                isUnauthorizedError(event.action.error)
            ) {
                markExpired()
            }
        })
        const unsubscribeMutations = queryClient.getMutationCache().subscribe((event) => {
            if (
                event.type === "updated" &&
                event.action.type === "error" &&
                isUnauthorizedError(event.action.error)
            ) {
                markExpired()
            }
        })

        return () => {
            unsubscribeApi()
            unsubscribeQueries()
            unsubscribeMutations()
        }
    }, [queryClient])

    return isExpired
}
