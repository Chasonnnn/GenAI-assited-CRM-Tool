/**
 * WebSocket hook for real-time notifications.
 * 
 * Usage:
 * const { isConnected, lastNotification } = useNotificationSocket()
 * 
 * The hook automatically:
 * - Connects when user is authenticated
 * - Reconnects at once when the server recycles the socket, else with exponential backoff
 * - Sends periodic pings to keep connection alive
 * - Invalidates notification queries on new messages and writes pushed counts to the count query
 */

import { useEffect, useReducer, useRef } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { useAuth } from '@/lib/auth-context'
import { getWebSocketUrl } from '@/lib/websocket-url'
import type { NotificationCounts, NotificationTier } from '@/lib/api/notifications'
import { notificationKeys } from '@/lib/hooks/use-notifications'
import {
    AUTH_CLOSE_CODES,
    MIN_RECYCLE_SOCKET_AGE_MS,
    SERVER_RECYCLE_CLOSE_CODE,
} from '@/lib/realtime-close-codes'

export interface NotificationSocketMessage {
    type: 'notification' | 'count_update'
    data: {
        id?: string
        title?: string
        body?: string
        type?: string
        tier?: NotificationTier
        action_count?: number
        updates_unread?: number
        // Entity data for deep-linking
        entity_type?: string
        entity_id?: string
    }
}

interface UseNotificationSocketOptions {
    enabled?: boolean
    reconnectInterval?: number
    maxReconnectAttempts?: number
}

type NotificationSocketState = {
    isConnected: boolean
    lastNotification: NotificationSocketMessage['data'] | null
}

type NotificationSocketAction =
    | { type: 'connected' }
    | { type: 'disconnected' }
    | { type: 'notification'; data: NotificationSocketMessage['data'] }

const initialNotificationSocketState: NotificationSocketState = {
    isConnected: false,
    lastNotification: null,
}

function notificationSocketReducer(
    state: NotificationSocketState,
    action: NotificationSocketAction
): NotificationSocketState {
    switch (action.type) {
        case 'connected':
            return { ...state, isConnected: true }
        case 'disconnected':
            return { ...state, isConnected: false }
        case 'notification':
            return { ...state, lastNotification: action.data }
    }
}

function reconnectRequestReducer(request: number): number {
    return request + 1
}

const ABNORMAL_CLOSE_CODE = 1006
const HANDSHAKE_RETRY_SUPPRESSION_MS = 5 * 60 * 1000

let handshakeRetrySuppressedUntil = 0

export function useNotificationSocket(options: UseNotificationSocketOptions = {}) {
    const {
        enabled = true,
        reconnectInterval = 3000,
        maxReconnectAttempts = 10,
    } = options

    const { user } = useAuth()
    const queryClient = useQueryClient()

    const [state, dispatch] = useReducer(
        notificationSocketReducer,
        initialNotificationSocketState
    )
    const [reconnectRequest, requestReconnect] = useReducer(reconnectRequestReducer, 0)

    const wsRef = useRef<WebSocket | null>(null)
    const isActiveRef = useRef(true)
    const manualCloseRef = useRef(false)
    const reconnectAttempts = useRef(0)
    const reconnectTimeout = useRef<ReturnType<typeof setTimeout> | null>(null)
    const pingInterval = useRef<ReturnType<typeof setInterval> | null>(null)
    const hasConnectedRef = useRef(false)

    // Connect on mount / when user changes
    useEffect(() => {
        function connectSocket() {
            if (!user || !enabled) return
            if (Date.now() < handshakeRetrySuppressedUntil) return

            const existing = wsRef.current
            if (existing && (existing.readyState === WebSocket.OPEN || existing.readyState === WebSocket.CONNECTING)) {
                return
            }

            const wsUrl = getWebSocketUrl('/ws/notifications')

            try {
                const ws = new WebSocket(wsUrl)
                let hasOpened = false
                let openedAt = 0
                wsRef.current = ws

                ws.onopen = () => {
                    hasOpened = true
                    openedAt = Date.now()
                    handshakeRetrySuppressedUntil = 0
                    if (!isActiveRef.current || !enabled || !user) {
                        ws.close(1000, 'Inactive')
                        return
                    }
                    dispatch({ type: 'connected' })
                    reconnectAttempts.current = 0
                    // Pushes sent while no socket was open are lost; reload what they would have changed.
                    if (hasConnectedRef.current) {
                        void queryClient.invalidateQueries({ queryKey: notificationKeys.all })
                    }
                    hasConnectedRef.current = true

                    // Start ping interval (every 30s)
                    pingInterval.current = setInterval(() => {
                        if (ws.readyState === WebSocket.OPEN) {
                            ws.send('ping')
                        }
                    }, 30000)
                }

                ws.onmessage = (event) => {
                    try {
                        const message: NotificationSocketMessage = JSON.parse(event.data)

                        if (message.type === 'notification') {
                            dispatch({ type: 'notification', data: message.data })
                            // Invalidate notifications query to trigger refetch
                            void queryClient.invalidateQueries({ queryKey: ['notifications'] })
                        } else if (message.type === 'count_update') {
                            const { action_count, updates_unread } = message.data
                            if (typeof action_count === 'number' && typeof updates_unread === 'number') {
                                queryClient.setQueryData<NotificationCounts>(notificationKeys.count(), {
                                    action_count,
                                    updates_unread,
                                })
                            }
                        }
                    } catch (e) {
                        // Handle pong or invalid JSON
                        if (event.data !== 'pong') {
                            console.warn('[WS] Failed to parse message:', e)
                        }
                    }
                }

                ws.onclose = (event) => {
                    const isServerRecycle = hasOpened
                        && event.code === SERVER_RECYCLE_CLOSE_CODE
                        && Date.now() - openedAt >= MIN_RECYCLE_SOCKET_AGE_MS
                    // A recycle reconnects at once; keep the connected state so polling fallbacks stay off.
                    if (!isServerRecycle) {
                        dispatch({ type: 'disconnected' })
                    }
                    if (pingInterval.current) {
                        clearInterval(pingInterval.current)
                        pingInterval.current = null
                    }
                    wsRef.current = null

                    if (!isActiveRef.current || !enabled || !user) {
                        if (isServerRecycle) dispatch({ type: 'disconnected' })
                        return
                    }

                    if (isServerRecycle) {
                        reconnectAttempts.current = 0
                        connectSocket()
                        return
                    }

                    if (AUTH_CLOSE_CODES.has(event.code)) {
                        reconnectAttempts.current = maxReconnectAttempts
                        return
                    }

                    if (!hasOpened && event.code === ABNORMAL_CLOSE_CODE) {
                        reconnectAttempts.current = maxReconnectAttempts
                        handshakeRetrySuppressedUntil = Date.now() + HANDSHAKE_RETRY_SUPPRESSION_MS
                        console.warn('[WS] Handshake rejected - notifications will use polling fallback')
                        return
                    }

                    if (manualCloseRef.current) {
                        manualCloseRef.current = false
                        connectSocket()
                        return
                    }

                    // Attempt reconnect with exponential backoff
                    if (reconnectAttempts.current < maxReconnectAttempts) {
                        const delay = reconnectInterval * Math.pow(2, reconnectAttempts.current)
                        reconnectAttempts.current++

                        reconnectTimeout.current = setTimeout(() => {
                            connectSocket()
                        }, delay)
                    }
                }

                ws.onerror = () => {
                    if (!isActiveRef.current || manualCloseRef.current) {
                        return
                    }
                    // Only log on first attempt to avoid console spam
                    if (reconnectAttempts.current === 0) {
                        console.warn('[WS] Connection failed - notifications will use polling fallback')
                    }
                }
            } catch (e) {
                console.error('[WS] Failed to create WebSocket:', e)
            }
        }

        isActiveRef.current = true
        connectSocket()

        return () => {
            isActiveRef.current = false
            if (reconnectTimeout.current) {
                clearTimeout(reconnectTimeout.current)
                reconnectTimeout.current = null
            }
            if (pingInterval.current) {
                clearInterval(pingInterval.current)
                pingInterval.current = null
            }
            if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
                manualCloseRef.current = true
                wsRef.current.close(1000, 'Component unmounted')
            }
        }
    }, [enabled, maxReconnectAttempts, queryClient, reconnectInterval, reconnectRequest, user])

    // Manual reconnect function
    function reconnect() {
        handshakeRetrySuppressedUntil = 0
        reconnectAttempts.current = 0
        if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
            manualCloseRef.current = true
            wsRef.current.close(1000, 'Manual reconnect')
            return
        }
        requestReconnect()
    }

    return {
        isConnected: state.isConnected,
        lastNotification: state.lastNotification,
        reconnect,
    }
}
