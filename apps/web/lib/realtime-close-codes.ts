/**
 * The API closes each /ws/notifications socket with this code before the platform request
 * timeout (WEBSOCKET_MAX_CONNECTION_AGE_SECONDS). Clients reconnect at once, with no backoff.
 */
export const SERVER_RECYCLE_CLOSE_CODE = 4000

/** Session revoked or invalid (4001) and origin or MFA rejected (4003): do not reconnect. */
export const AUTH_CLOSE_CODES: ReadonlySet<number> = new Set([4001, 4003])
