import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"
import { act, render } from "@testing-library/react"
import { useQueryClient, type QueryClient } from "@tanstack/react-query"

import { useNotificationSocket } from "@/lib/hooks/use-notification-socket"
import { getWebSocketUrl } from "@/lib/websocket-url"

// A stable user keeps the connect effect from re-running on every render.
const authState = vi.hoisted(() => ({ user: { id: "user-1" } }))

vi.mock("@/lib/auth-context", () => ({
    useAuth: () => authState,
}))

vi.mock("@/lib/websocket-url", () => ({
    getWebSocketUrl: vi.fn(() => "ws://127.0.0.1:8000/ws/notifications"),
}))

class MockWebSocket {
    static OPEN = 1
    static CLOSED = 3
    static CONNECTING = 0
    static instances: MockWebSocket[] = []

    readyState = MockWebSocket.OPEN
    url: string
    onopen?: () => void
    onmessage?: (event: { data: string }) => void
    onerror?: () => void
    onclose?: (event: { code: number; reason: string }) => void

    constructor(url: string) {
        this.url = url
        MockWebSocket.instances.push(this)
    }

    send() {}

    close(code = 1000, reason = "closed") {
        this.readyState = MockWebSocket.CLOSED
        this.onclose?.({ code, reason })
    }

    failHandshake() {
        this.readyState = MockWebSocket.CLOSED
        this.onerror?.()
        this.onclose?.({ code: 1006, reason: "" })
    }
}

function NotificationSocketHarness({ onClient }: { onClient?: (client: QueryClient) => void }) {
    const client = useQueryClient()
    onClient?.(client)
    useNotificationSocket()
    return null
}

function ConnectionStateHarness({
    onRender,
}: {
    onRender: (client: QueryClient, isConnected: boolean) => void
}) {
    const client = useQueryClient()
    const { isConnected } = useNotificationSocket()
    onRender(client, isConnected)
    return null
}

describe("useNotificationSocket", () => {
    beforeEach(() => {
        MockWebSocket.instances = []
        vi.stubGlobal("WebSocket", MockWebSocket)
    })

    afterEach(() => {
        vi.useRealTimers()
        vi.unstubAllGlobals()
    })

    it("uses the shared websocket URL resolver for loopback-safe connections", () => {
        render(<NotificationSocketHarness />)

        const ws = MockWebSocket.instances[0]
        if (!ws) {
            throw new Error("WebSocket instance was not created")
        }

        expect(getWebSocketUrl).toHaveBeenCalledWith("/ws/notifications")
        expect(ws.url).toBe("ws://127.0.0.1:8000/ws/notifications")
    })

    it("writes pushed counts to the notification count query", () => {
        let client: QueryClient | undefined
        render(<NotificationSocketHarness onClient={(value) => { client = value }} />)
        const ws = MockWebSocket.instances[0]
        if (!ws || !client) {
            throw new Error("Harness did not mount")
        }

        act(() => {
            ws.onopen?.()
            ws.onmessage?.({
                data: JSON.stringify({
                    type: "count_update",
                    data: { action_count: 2, updates_unread: 5 },
                }),
            })
        })

        expect(client.getQueryData(["notifications", "count"])).toEqual({
            action_count: 2,
            updates_unread: 5,
        })
    })

    it("does not reconnect after an auth-required close", () => {
        vi.useFakeTimers()
        render(<NotificationSocketHarness />)

        const ws = MockWebSocket.instances[0]
        if (!ws) {
            throw new Error("WebSocket instance was not created")
        }

        ws.close(4001, "Authentication required")
        vi.advanceTimersByTime(3000)

        expect(MockWebSocket.instances).toHaveLength(1)
    })

    it("does not reconnect after a rejected websocket handshake", () => {
        vi.useFakeTimers()
        render(<NotificationSocketHarness />)

        const ws = MockWebSocket.instances[0]
        if (!ws) {
            throw new Error("WebSocket instance was not created")
        }

        act(() => {
            ws.failHandshake()
            vi.advanceTimersByTime(3000)
        })

        expect(MockWebSocket.instances).toHaveLength(1)
    })

    it("reconnects at once without backoff or a disconnected state when the server recycles the socket", () => {
        vi.useFakeTimers()
        // An earlier rejected handshake suppresses reconnects for 5 minutes.
        vi.setSystemTime(Date.now() + 60 * 60 * 1000)
        let client: QueryClient | undefined
        const states: boolean[] = []
        render(
            <ConnectionStateHarness
                onRender={(value, isConnected) => {
                    client = value
                    states.push(isConnected)
                }}
            />,
        )
        const first = MockWebSocket.instances[0]
        if (!first || !client) {
            throw new Error("Harness did not mount")
        }
        const invalidate = vi.spyOn(client, "invalidateQueries")

        act(() => {
            first.onopen?.()
        })
        expect(invalidate).not.toHaveBeenCalled()
        states.length = 0

        act(() => {
            vi.advanceTimersByTime(10_000)
            first.close(4000, "Connection max age reached")
        })

        expect(MockWebSocket.instances).toHaveLength(2)
        const second = MockWebSocket.instances[1]
        act(() => {
            second?.onopen?.()
        })
        expect(states).not.toContain(false)
        // Pushes during the gap are lost; the reconnect reloads notification queries.
        expect(invalidate).toHaveBeenCalledWith({ queryKey: ["notifications"] })

        // Repeated recycles never grow a delay.
        act(() => {
            vi.advanceTimersByTime(10_000)
            second?.close(4000, "Connection max age reached")
        })
        expect(MockWebSocket.instances).toHaveLength(3)
    })

    it("takes the backoff path when a recycle close comes before the socket age floor", () => {
        vi.useFakeTimers()
        // An earlier rejected handshake suppresses reconnects for 5 minutes.
        vi.setSystemTime(Date.now() + 60 * 60 * 1000)
        render(<NotificationSocketHarness />)
        const ws = MockWebSocket.instances[0]
        if (!ws) {
            throw new Error("WebSocket instance was not created")
        }

        act(() => {
            ws.onopen?.()
            ws.close(4000, "Connection max age reached")
        })
        expect(MockWebSocket.instances).toHaveLength(1)

        act(() => {
            vi.advanceTimersByTime(2_999)
        })
        expect(MockWebSocket.instances).toHaveLength(1)

        act(() => {
            vi.advanceTimersByTime(1)
        })
        expect(MockWebSocket.instances).toHaveLength(2)
    })

    it("keeps backoff for an abnormal close after the socket opened", () => {
        vi.useFakeTimers()
        // An earlier rejected handshake suppresses reconnects for 5 minutes.
        vi.setSystemTime(Date.now() + 60 * 60 * 1000)
        render(<NotificationSocketHarness />)
        const ws = MockWebSocket.instances[0]
        if (!ws) {
            throw new Error("WebSocket instance was not created")
        }

        act(() => {
            ws.onopen?.()
            ws.close(1006, "")
        })
        expect(MockWebSocket.instances).toHaveLength(1)

        act(() => {
            vi.advanceTimersByTime(3000)
        })
        expect(MockWebSocket.instances).toHaveLength(2)
    })
})
