import type { ReactNode } from "react"
import { afterEach, vi } from 'vitest'
import { cleanup } from '@testing-library/react'
import '@testing-library/jest-dom/vitest'

vi.mock('@testing-library/react', async (importOriginal) => {
    const testingLibrary = await importOriginal<typeof import('@testing-library/react')>()
    const React = await import('react')
    const { QueryClient, QueryClientProvider } = await import('@tanstack/react-query')

    function createWrapper(OuterWrapper?: React.ComponentType<{ children: React.ReactNode }>) {
        const queryClient = new QueryClient({
            defaultOptions: {
                queries: { retry: false, gcTime: Infinity },
                mutations: { retry: false },
            },
        })

        return function TestQueryClientWrapper({ children }: { children: React.ReactNode }) {
            const content = OuterWrapper
                ? React.createElement(OuterWrapper, null, children)
                : children

            return React.createElement(QueryClientProvider, { client: queryClient }, content)
        }
    }

    return {
        ...testingLibrary,
        render: (
            ui: React.ReactNode,
            options: Parameters<typeof testingLibrary.render>[1] = {},
        ) => testingLibrary.render(ui, {
            ...options,
            wrapper: createWrapper(options.wrapper),
        }),
        renderHook: (
            callback: Parameters<typeof testingLibrary.renderHook>[0],
            options: Parameters<typeof testingLibrary.renderHook>[1] = {},
        ) => testingLibrary.renderHook(callback, {
            ...options,
            wrapper: createWrapper(options.wrapper),
        }),
    }
})

vi.mock('@/lib/context/ai-context', () => ({
    AIContextProvider: ({ children }: { children: ReactNode }) => children,
    useAIContext: () => ({
        entityType: null,
        entityId: null,
        entityName: null,
        isOpen: false,
        togglePanel: vi.fn(),
        openPanel: vi.fn(),
        closePanel: vi.fn(),
        setContext: vi.fn(),
        clearContext: vi.fn(),
        canUseAI: false,
        isAIEnabled: false,
    }),
    useSetAIContext: () => {},
}))


// jsdom 31 schedules rendering frames with the global setTimeout. A frame requested while a test
// uses fake timers holds a fake timer that never fires after vi.useRealTimers(), and every later
// requestAnimationFrame in the worker then waits on it. Start each test with a fresh scheduler.
// Remove this block when jsdom schedules frames without the global setTimeout, or when no test
// requests a frame under fake timers. Check by deleting the block and running
// `pnpm test -- --maxWorkers=1`: the serial run must pass (with jsdom 31.3.0 it fails 53 tests).
const jsdomWindow = window as typeof window & { _renderingScheduler?: object; _document?: object }

afterEach(() => {
    cleanup()
    const scheduler = jsdomWindow._renderingScheduler
    if (!scheduler || !jsdomWindow._document) {
        throw new Error("tests/setup.ts cannot reach jsdom's rendering scheduler.")
    }
    const RenderingScheduler = scheduler.constructor as new (root: object) => object
    jsdomWindow._renderingScheduler = new RenderingScheduler(jsdomWindow._document)
})

// ----------------------------------------------------------------------------
// JSDOM polyfills for UI libs (Base UI, charts, etc.)
// ----------------------------------------------------------------------------

Object.defineProperty(window, 'matchMedia', {
    writable: true,
    value: (query: string) => ({
        matches: false,
        media: query,
        onchange: null,
        addListener: vi.fn(), // deprecated
        removeListener: vi.fn(), // deprecated
        addEventListener: vi.fn(),
        removeEventListener: vi.fn(),
        dispatchEvent: vi.fn(),
    }),
})

class MockResizeObserver {
    observe() {}
    unobserve() {}
    disconnect() {}
}

globalThis.ResizeObserver = globalThis.ResizeObserver ?? MockResizeObserver

class MockIntersectionObserver {
    observe() {}
    unobserve() {}
    disconnect() {}
}

globalThis.IntersectionObserver = globalThis.IntersectionObserver ?? MockIntersectionObserver

class MockWebSocket {
    static OPEN = 1
    static CLOSED = 3
    static CONNECTING = 0
    static CLOSING = 2
    readyState = MockWebSocket.OPEN
    onopen: ((event: Event) => void) | null = null
    onmessage: ((event: MessageEvent) => void) | null = null
    onclose: ((event: CloseEvent) => void) | null = null
    onerror: ((event: Event) => void) | null = null

    constructor() {
        Promise.resolve().then(() => this.onopen?.(new Event('open')))
    }

    send() {}

    close() {
        this.readyState = MockWebSocket.CLOSED
        this.onclose?.(new CloseEvent('close'))
    }
}

// Avoid real socket handles keeping the test process alive.
vi.stubGlobal('WebSocket', MockWebSocket)

// Clipboard is used in Surrogate Detail page.
Object.defineProperty(navigator, 'clipboard', {
    value: navigator.clipboard ?? {
        writeText: vi.fn(),
    },
})

// JSDOM doesn't implement scrollIntoView (used in AI Assistant).
if (!Element.prototype.scrollIntoView) {
    Element.prototype.scrollIntoView = vi.fn()
}

// Base UI ScrollArea uses getAnimations() for smooth updates.
if (!Element.prototype.getAnimations) {
    Element.prototype.getAnimations = () => []
}

// JSDOM navigation stubs to avoid "Not implemented: navigation" warnings.
const noopNavigate = vi.fn()
try {
    Object.defineProperty(window.location, 'assign', { configurable: true, value: noopNavigate })
    Object.defineProperty(window.location, 'replace', { configurable: true, value: noopNavigate })
    Object.defineProperty(window.location, 'reload', { configurable: true, value: noopNavigate })
} catch {
    Object.defineProperty(window, 'location', {
        writable: true,
        value: {
            href: window.location.href,
            origin: window.location.origin,
            protocol: window.location.protocol,
            host: window.location.host,
            hostname: window.location.hostname,
            port: window.location.port,
            pathname: window.location.pathname,
            search: window.location.search,
            hash: window.location.hash,
            ancestorOrigins: window.location.ancestorOrigins,
            assign: noopNavigate,
            replace: noopNavigate,
            reload: noopNavigate,
        },
    })
}
