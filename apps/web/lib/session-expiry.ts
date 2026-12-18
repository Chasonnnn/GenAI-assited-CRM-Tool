type SessionExpiredListener = () => void

const listeners = new Set<SessionExpiredListener>()

/** True for an error that carries HTTP 401, directly or on `response`. */
export function isUnauthorizedError(error: unknown): boolean {
    if (!error || typeof error !== "object") return false
    if ("status" in error && error.status === 401) return true
    return (
        "response" in error &&
        !!error.response &&
        typeof error.response === "object" &&
        "status" in error.response &&
        error.response.status === 401
    )
}

/** Called by the API client when an authenticated call returns 401. */
export function reportSessionExpired(): void {
    for (const listener of [...listeners]) listener()
}

/** Only the signed-in app shell listens, so public pages and the login page never react. */
export function subscribeSessionExpired(listener: SessionExpiredListener): () => void {
    listeners.add(listener)
    return () => {
        listeners.delete(listener)
    }
}
