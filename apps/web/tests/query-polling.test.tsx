import { act, renderHook } from "@testing-library/react"
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"

import { ApiError } from "@/lib/api"
import { useInterviewAppointment } from "@/lib/hooks/use-interview-appointment"
import { MAX_POLL_BACKOFF_MS, nextPollInterval } from "@/lib/query-polling"

const mocks = vi.hoisted(() => ({
    getInterviewAppointment: vi.fn(),
}))

vi.mock("@/lib/api/interview-appointment", () => ({
    getInterviewAppointment: mocks.getInterviewAppointment,
}))

type State = Parameters<typeof nextPollInterval>[0]

function errorState(overrides: Partial<State> = {}): State {
    return {
        status: "error",
        error: new ApiError(500, "Internal Server Error"),
        dataUpdatedAt: 0,
        errorUpdatedAt: 0,
        errorUpdateCount: 1,
        ...overrides,
    }
}

describe("nextPollInterval", () => {
    it("keeps the interval while the query is healthy", () => {
        expect(nextPollInterval({ ...errorState(), status: "success", error: null }, 30_000)).toBe(30_000)
        expect(nextPollInterval({ ...errorState(), status: "pending", error: null }, 2_000)).toBe(2_000)
    })

    it("does not poll when the caller asks for no polling", () => {
        expect(nextPollInterval(errorState({ status: "success", error: null }), false)).toBe(false)
        expect(nextPollInterval(errorState({ status: "success", error: null }), undefined)).toBe(false)
        expect(nextPollInterval(errorState({ status: "success", error: null }), 0)).toBe(false)
    })

    it.each([401, 403, 404, 410])("stops after a %s response", (status) => {
        expect(nextPollInterval(errorState({ error: new ApiError(status, "x") }), 2_000)).toBe(false)
    })

    it("doubles the delay per failure before the first success", () => {
        expect(nextPollInterval(errorState({ errorUpdateCount: 1 }), 2_000)).toBe(4_000)
        expect(nextPollInterval(errorState({ errorUpdateCount: 3 }), 2_000)).toBe(16_000)
        expect(nextPollInterval(errorState({ errorUpdateCount: 40 }), 2_000)).toBe(MAX_POLL_BACKOFF_MS)
    })

    it("waits as long as the query has been failing after a success", () => {
        expect(nextPollInterval(errorState({ dataUpdatedAt: 1_000, errorUpdatedAt: 3_000 }), 2_000)).toBe(4_000)
        expect(nextPollInterval(errorState({ dataUpdatedAt: 1_000, errorUpdatedAt: 61_000 }), 2_000)).toBe(60_000)
        expect(
            nextPollInterval(errorState({ dataUpdatedAt: 1_000, errorUpdatedAt: 3_600_000 }), 2_000),
        ).toBe(MAX_POLL_BACKOFF_MS)
    })
})

describe("useInterviewAppointment polling", () => {
    beforeEach(() => {
        vi.useFakeTimers()
        mocks.getInterviewAppointment.mockReset()
    })

    afterEach(() => {
        vi.useRealTimers()
    })

    it.each([401, 403])("stops polling after the session answers %s", async (status) => {
        // A cached pending sync state polls every 2 s; the expired session must end that loop.
        mocks.getInterviewAppointment
            .mockResolvedValueOnce({ appointment: null, external_sync_status: "pending" })
            .mockRejectedValue(new ApiError(status, "Unauthorized"))

        renderHook(() => useInterviewAppointment("surrogate-1"))
        await act(async () => {
            await vi.advanceTimersByTimeAsync(0)
        })
        expect(mocks.getInterviewAppointment).toHaveBeenCalledTimes(1)

        await act(async () => {
            await vi.advanceTimersByTimeAsync(2_000)
        })
        expect(mocks.getInterviewAppointment).toHaveBeenCalledTimes(2)

        await act(async () => {
            await vi.advanceTimersByTimeAsync(10 * 60 * 1000)
        })
        expect(mocks.getInterviewAppointment).toHaveBeenCalledTimes(2)
    })

    it("backs off while the API keeps failing", async () => {
        mocks.getInterviewAppointment
            .mockResolvedValueOnce({ appointment: null, external_sync_status: "pending" })
            .mockRejectedValue(new ApiError(503, "Service Unavailable"))

        renderHook(() => useInterviewAppointment("surrogate-1"))
        await act(async () => {
            await vi.advanceTimersByTimeAsync(60_000)
        })

        // Without backoff a 2 s poll makes 30 calls in a minute.
        expect(mocks.getInterviewAppointment.mock.calls.length).toBeLessThanOrEqual(6)
    })
})
