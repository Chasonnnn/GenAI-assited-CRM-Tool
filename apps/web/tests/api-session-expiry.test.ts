import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"

import api, { ApiError } from "@/lib/api"
import { subscribeSessionExpired } from "@/lib/session-expiry"

describe("API client session expiry", () => {
    const listener = vi.fn()
    let unsubscribe: () => void

    beforeEach(() => {
        listener.mockReset()
        unsubscribe = subscribeSessionExpired(listener)
    })

    afterEach(() => {
        unsubscribe()
        vi.restoreAllMocks()
    })

    it("reports an expired session when an authenticated call returns 401", async () => {
        vi.spyOn(globalThis, "fetch").mockResolvedValue(
            Response.json({ detail: "Session revoked or expired" }, { status: 401 }),
        )

        await expect(api.get("/surrogates/s-1/interview-appointment")).rejects.toBeInstanceOf(ApiError)

        expect(listener).toHaveBeenCalledTimes(1)
    })

    it("does not report the session probe, which answers 401 when nobody is signed in", async () => {
        vi.spyOn(globalThis, "fetch").mockResolvedValue(
            Response.json({ detail: "Not authenticated" }, { status: 401 }),
        )

        await expect(api.get("/auth/me", { expectUnauthorized: true })).rejects.toMatchObject({ status: 401 })

        expect(listener).not.toHaveBeenCalled()
    })

    it.each([403, 404, 500])("does not report a %s response", async (status) => {
        vi.spyOn(globalThis, "fetch").mockResolvedValue(Response.json({ detail: "x" }, { status }))

        await expect(api.get("/matches/m-1")).rejects.toMatchObject({ status })

        expect(listener).not.toHaveBeenCalled()
    })

    it("does not send the expectUnauthorized option to fetch", async () => {
        const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValue(Response.json({ ok: true }))

        await api.get("/auth/me", { expectUnauthorized: true })

        const [, init] = fetchSpy.mock.calls[0] ?? []
        expect(init).not.toHaveProperty("expectUnauthorized")
    })
})
