import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { render, act } from '@testing-library/react'
import { useQueryClient } from '@tanstack/react-query'

vi.mock("@tanstack/react-query", async (importOriginal) => {
    const actual = await importOriginal<typeof import("@tanstack/react-query")>()
    return { ...actual, useQueryClient: vi.fn() }
})

import { useDashboardSocket } from '@/lib/hooks/use-dashboard-socket'
import { getWebSocketUrl } from '@/lib/websocket-url'

// A stable user keeps the connect effect from re-running on every render.
const authState = vi.hoisted(() => ({ user: { id: 'user-1' } }))

vi.mock('@/lib/auth-context', () => ({
    useAuth: () => authState,
}))

vi.mock('@/lib/websocket-url', () => ({
    getWebSocketUrl: vi.fn(() => 'ws://127.0.0.1:8000/ws/notifications'),
}))

class MockWebSocket {
    static OPEN = 1
    static CLOSED = 3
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

    close(code = 1000, reason = 'closed') {
        this.readyState = MockWebSocket.CLOSED
        this.onclose?.({ code, reason })
    }

    failHandshake() {
        this.readyState = MockWebSocket.CLOSED
        this.onerror?.()
        this.onclose?.({ code: 1006, reason: '' })
    }

    emitMessage(data: string) {
        this.onmessage?.({ data })
    }
}

function DashboardSocketHarness() {
    useDashboardSocket(true)
    return null
}

describe('useDashboardSocket', () => {
    let errorSpy: ReturnType<typeof vi.spyOn>
    const invalidateQueries = vi.fn()

    beforeEach(() => {
        MockWebSocket.instances = []
        vi.stubGlobal('WebSocket', MockWebSocket)
        errorSpy = vi.spyOn(console, 'error').mockImplementation(() => {})
        invalidateQueries.mockReset()
        vi.mocked(useQueryClient).mockReturnValue({ invalidateQueries } as never)
    })

    afterEach(() => {
        errorSpy.mockRestore()
        vi.useRealTimers()
        vi.unstubAllGlobals()
    })

    it('ignores pong and non-JSON messages without logging errors', () => {
        render(<DashboardSocketHarness />)

        const ws = MockWebSocket.instances[0]
        if (!ws) {
            throw new Error('WebSocket instance was not created')
        }

        act(() => {
            ws.emitMessage('pong')
            ws.emitMessage('not-json')
            ws.emitMessage('still-not-json')
        })

        expect(errorSpy).not.toHaveBeenCalled()
    })

    it('invalidates all surrogate stats queries on stats updates', () => {
        render(<DashboardSocketHarness />)

        const ws = MockWebSocket.instances[0]
        if (!ws) {
            throw new Error('WebSocket instance was not created')
        }

        act(() => {
            ws.emitMessage(JSON.stringify({ type: 'stats_update', data: { total: 123 } }))
        })

        expect(invalidateQueries).toHaveBeenCalledWith({
            queryKey: ['surrogates', 'stats'],
            refetchType: 'active',
        })
    })

    it('uses the shared websocket URL resolver for loopback-safe connections', () => {
        render(<DashboardSocketHarness />)

        const ws = MockWebSocket.instances[0]
        if (!ws) {
            throw new Error('WebSocket instance was not created')
        }

        expect(getWebSocketUrl).toHaveBeenCalledWith('/ws/notifications')
        expect(ws.url).toBe('ws://127.0.0.1:8000/ws/notifications')
    })

    it('does not reconnect after a forbidden close', () => {
        vi.useFakeTimers()
        render(<DashboardSocketHarness />)

        const ws = MockWebSocket.instances[0]
        if (!ws) {
            throw new Error('WebSocket instance was not created')
        }

        act(() => {
            ws.close(4003, 'MFA required')
            vi.advanceTimersByTime(1000)
        })

        expect(MockWebSocket.instances).toHaveLength(1)
    })

    it('does not reconnect after a rejected websocket handshake', () => {
        vi.useFakeTimers()
        render(<DashboardSocketHarness />)

        const ws = MockWebSocket.instances[0]
        if (!ws) {
            throw new Error('WebSocket instance was not created')
        }

        act(() => {
            ws.failHandshake()
            vi.advanceTimersByTime(1000)
        })

        expect(MockWebSocket.instances).toHaveLength(1)
    })

    it('reconnects at once when the server recycles the socket and refetches visible stats', () => {
        vi.useFakeTimers()
        // An earlier rejected handshake suppresses reconnects for 5 minutes.
        vi.setSystemTime(Date.now() + 60 * 60 * 1000)
        render(<DashboardSocketHarness />)

        const first = MockWebSocket.instances[0]
        if (!first) {
            throw new Error('WebSocket instance was not created')
        }

        act(() => {
            first.onopen?.()
        })
        expect(invalidateQueries).not.toHaveBeenCalled()

        act(() => {
            vi.advanceTimersByTime(10_000)
            first.close(4000, 'Connection max age reached')
        })
        expect(MockWebSocket.instances).toHaveLength(2)

        act(() => {
            MockWebSocket.instances[1]?.onopen?.()
        })
        expect(invalidateQueries).toHaveBeenCalledWith({
            queryKey: ['surrogates', 'stats'],
            refetchType: 'active',
        })
    })

    it('takes the backoff path when a recycle close comes before the socket age floor', () => {
        vi.useFakeTimers()
        // An earlier rejected handshake suppresses reconnects for 5 minutes.
        vi.setSystemTime(Date.now() + 60 * 60 * 1000)
        render(<DashboardSocketHarness />)

        const ws = MockWebSocket.instances[0]
        if (!ws) {
            throw new Error('WebSocket instance was not created')
        }

        act(() => {
            ws.onopen?.()
            ws.close(4000, 'Connection max age reached')
        })
        expect(MockWebSocket.instances).toHaveLength(1)

        act(() => {
            vi.advanceTimersByTime(999)
        })
        expect(MockWebSocket.instances).toHaveLength(1)

        act(() => {
            vi.advanceTimersByTime(1)
        })
        expect(MockWebSocket.instances).toHaveLength(2)
    })

    it('does not treat a recycle code before the socket opened as a recycle', () => {
        vi.useFakeTimers()
        // An earlier rejected handshake suppresses reconnects for 5 minutes.
        vi.setSystemTime(Date.now() + 60 * 60 * 1000)
        render(<DashboardSocketHarness />)

        const ws = MockWebSocket.instances[0]
        if (!ws) {
            throw new Error('WebSocket instance was not created')
        }

        act(() => {
            ws.close(4000, 'Connection max age reached')
        })
        expect(MockWebSocket.instances).toHaveLength(1)

        act(() => {
            vi.advanceTimersByTime(1000)
        })
        expect(MockWebSocket.instances).toHaveLength(2)
    })
})
