import type { Query, QueryKey } from "@tanstack/react-query"

/** No later poll can change these answers: no session, no permission, or no record. */
const STOP_POLLING_STATUSES = new Set([401, 403, 404, 410])

/** The longest wait between polls while a query keeps failing. */
export const MAX_POLL_BACKOFF_MS = 5 * 60 * 1000

type PollingState = Pick<
    Query["state"],
    "status" | "dataUpdatedAt" | "errorUpdatedAt" | "errorUpdateCount"
> & { error: unknown }

type PollingQuery<TQueryFnData, TError, TQueryData, TQueryKey extends QueryKey> = Query<
    TQueryFnData,
    TError,
    TQueryData,
    TQueryKey
>

type IntervalSource<TQueryFnData, TError, TQueryData, TQueryKey extends QueryKey> =
    | number
    | false
    | undefined
    | ((query: PollingQuery<TQueryFnData, TError, TQueryData, TQueryKey>) => number | false | undefined)

function errorStatus(error: unknown): number | undefined {
    if (!error || typeof error !== "object" || !("status" in error)) return undefined
    const { status } = error as { status: unknown }
    return typeof status === "number" ? status : undefined
}

/**
 * The next poll delay for a query that polls every `intervalMs` while healthy.
 * Stops on 401, 403, 404 and 410. Other failures back off: before any success the delay
 * doubles per failure; after a success the delay equals the time the query has been failing.
 */
export function nextPollInterval(
    state: PollingState,
    intervalMs: number | false | undefined,
): number | false {
    if (!intervalMs || intervalMs <= 0) return false
    if (state.status !== "error") return intervalMs

    const status = errorStatus(state.error)
    if (status !== undefined && STOP_POLLING_STATUSES.has(status)) return false

    const backoff = state.dataUpdatedAt > 0
        ? Math.max(intervalMs * 2, state.errorUpdatedAt - state.dataUpdatedAt)
        : intervalMs * 2 ** Math.min(Math.max(state.errorUpdateCount, 1), 16)
    return Math.min(MAX_POLL_BACKOFF_MS, backoff)
}

/**
 * The only way to give a query a `refetchInterval`: polling stops on auth, permission and
 * missing-record errors and backs off on other errors. Pass a fixed interval or a function
 * of the query; `false` means no polling.
 */
export function pollingInterval<
    TQueryFnData = unknown,
    TError = Error,
    TQueryData = TQueryFnData,
    TQueryKey extends QueryKey = QueryKey,
>(interval: IntervalSource<TQueryFnData, TError, TQueryData, TQueryKey>) {
    return (query: PollingQuery<TQueryFnData, TError, TQueryData, TQueryKey>): number | false =>
        nextPollInterval(query.state, typeof interval === "function" ? interval(query) : interval)
}
