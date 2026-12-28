import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"

import api from "@/lib/api"

const fetchMock = vi.fn()

function sentHeaders(): Headers {
    return new Headers(fetchMock.mock.calls[0]?.[1]?.headers)
}

describe("API request headers", () => {
    beforeEach(() => {
        document.cookie = "crm_csrf=token-1"
        fetchMock.mockReset().mockResolvedValue(Response.json({}))
        vi.stubGlobal("fetch", fetchMock)
    })

    afterEach(() => {
        document.cookie = "crm_csrf=; expires=Thu, 01 Jan 1970 00:00:00 GMT"
        vi.unstubAllGlobals()
    })

    // Either header makes the browser send an OPTIONS request before the read.
    it("sends a read without a CSRF token or content type", async () => {
        await api.get("/tasks")

        expect(sentHeaders().has("X-CSRF-Token")).toBe(false)
        expect(sentHeaders().has("Content-Type")).toBe(false)
        expect(fetchMock.mock.calls[0]?.[1]?.credentials).toBe("include")
    })

    it("keeps the headers that a caller adds to a read", async () => {
        await api.get("/tasks", { headers: { "X-Custom": "1" } })

        expect(sentHeaders().get("X-Custom")).toBe("1")
    })

    it.each([
        ["post", () => api.post("/tasks", { title: "A" })],
        ["put", () => api.put("/tasks", { title: "A" })],
        ["patch", () => api.patch("/tasks", { title: "A" })],
    ])("sends the CSRF token and JSON content type with %s", async (_method, send) => {
        await send()

        expect(sentHeaders().get("X-CSRF-Token")).toBe("token-1")
        expect(sentHeaders().get("Content-Type")).toBe("application/json")
    })

    it.each([
        ["post", () => api.post("/tasks/1/complete")],
        ["delete", () => api.delete("/tasks/1")],
        ["upload", () => api.upload("/files", new FormData())],
    ])("sends the CSRF token with %s when there is no JSON body", async (_method, send) => {
        await send()

        expect(sentHeaders().get("X-CSRF-Token")).toBe("token-1")
        expect(sentHeaders().has("Content-Type")).toBe(false)
    })
})
