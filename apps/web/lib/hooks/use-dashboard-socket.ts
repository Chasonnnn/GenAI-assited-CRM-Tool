/**
 * WebSocket hook for real-time dashboard stats updates.
 * 
 * Connects to /ws/notifications and listens for 'stats_update' messages.
 * Updates React Query cache when new stats are received.
 * Reconnects at once when the server recycles the socket, else with exponential backoff.
 */

import { useEffect, useRef, useState } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import { surrogateKeys } from './use-surrogates';
import { useAuth } from '@/lib/auth-context';
import { getWebSocketUrl } from '@/lib/websocket-url';
import {
    AUTH_CLOSE_CODES,
    MIN_RECYCLE_SOCKET_AGE_MS,
    SERVER_RECYCLE_CLOSE_CODE,
} from '@/lib/realtime-close-codes';

const MAX_RECONNECT_DELAY = 30000; // 30 seconds max
const INITIAL_RECONNECT_DELAY = 1000; // Start with 1 second
const ABNORMAL_CLOSE_CODE = 1006;
const HANDSHAKE_RETRY_SUPPRESSION_MS = 5 * 60 * 1000;

let handshakeRetrySuppressedUntil = 0;

interface WebSocketMessage {
    type: 'notification' | 'count_update' | 'stats_update';
    data: unknown;
}

/**
 * Hook to connect to WebSocket for real-time dashboard updates.
 * 
 * Automatically:
 * - Connects on mount
 * - Reconnects on disconnect with exponential backoff
 * - Updates React Query cache when stats are received
 * - Cleans up on unmount
 */
export function useDashboardSocket(enabled: boolean = true) {
    const queryClient = useQueryClient();
    const { user } = useAuth();
    const wsRef = useRef<WebSocket | null>(null);
    const isActiveRef = useRef(true);
    const manualCloseRef = useRef(false);
    const reconnectTimeoutRef = useRef<NodeJS.Timeout | null>(null);
    const reconnectDelayRef = useRef(INITIAL_RECONNECT_DELAY);
    const errorLoggedRef = useRef(false);
    const hasConnectedRef = useRef(false);
    const [isConnected, setIsConnected] = useState(false);

    // Keep connection alive with periodic pings
    useEffect(() => {
        if (!enabled) return;

        const pingInterval = setInterval(() => {
            if (wsRef.current?.readyState === WebSocket.OPEN) {
                wsRef.current.send('ping');
            }
        }, 30000); // Ping every 30 seconds

        return () => clearInterval(pingInterval);
    }, [enabled]);

    // Connect on mount, disconnect on unmount
    useEffect(() => {
        function connectSocket() {
            if (!enabled || !user) {
                return;
            }
            if (Date.now() < handshakeRetrySuppressedUntil) {
                return;
            }
            const existing = wsRef.current
            if (existing && (existing.readyState === WebSocket.OPEN || existing.readyState === WebSocket.CONNECTING)) {
                return
            }

            try {
                const ws = new WebSocket(getWebSocketUrl('/ws/notifications'));
                let hasOpened = false;
                let openedAt = 0;

                ws.onopen = () => {
                    hasOpened = true;
                    openedAt = Date.now();
                    handshakeRetrySuppressedUntil = 0;
                    if (!isActiveRef.current || !enabled || !user) {
                        ws.close(1000, "Inactive");
                        return;
                    }
                    setIsConnected(true);
                    reconnectDelayRef.current = INITIAL_RECONNECT_DELAY; // Reset delay on successful connect
                    errorLoggedRef.current = false;
                    // Stats pushed while no socket was open are lost; refetch the visible ones.
                    if (hasConnectedRef.current) {
                        void queryClient.invalidateQueries({
                            queryKey: surrogateKeys.stats(),
                            refetchType: 'active',
                        });
                    }
                    hasConnectedRef.current = true;
                };

                ws.onmessage = (event) => {
                    if (event.data === 'pong') {
                        return;
                    }

                    if (typeof event.data !== 'string') {
                        return;
                    }

                    const trimmed = event.data.trim();
                    if (!trimmed || (trimmed[0] !== '{' && trimmed[0] !== '[')) {
                        return;
                    }

                    let parsed: unknown
                    try {
                        parsed = JSON.parse(trimmed)
                    } catch {
                        return
                    }

                    if (!parsed || typeof parsed !== 'object') {
                        return
                    }

                    const message = parsed as WebSocketMessage
                    if (message.type === 'stats_update') {
                        // Stats payloads are org-wide; invalidate all keyed variants so
                        // owner/date filtered queries refetch with their own params.
                        void queryClient.invalidateQueries({
                            queryKey: surrogateKeys.stats(),
                            refetchType: 'active',
                        })
                    }
                };

                ws.onerror = () => {
                    if (!isActiveRef.current || manualCloseRef.current) {
                        return;
                    }
                    errorLoggedRef.current = true;
                };

                ws.onclose = (event) => {
                    const isServerRecycle = hasOpened
                        && event.code === SERVER_RECYCLE_CLOSE_CODE
                        && Date.now() - openedAt >= MIN_RECYCLE_SOCKET_AGE_MS;
                    if (!isServerRecycle) {
                        setIsConnected(false);
                    }
                    wsRef.current = null;

                    if (!isActiveRef.current || !enabled || !user) {
                        if (isServerRecycle) setIsConnected(false);
                        return;
                    }

                    if (isServerRecycle) {
                        reconnectDelayRef.current = INITIAL_RECONNECT_DELAY;
                        connectSocket();
                        return;
                    }

                    if (manualCloseRef.current) {
                        manualCloseRef.current = false;
                        connectSocket();
                        return;
                    }

                    if (AUTH_CLOSE_CODES.has(event.code)) {
                        reconnectDelayRef.current = MAX_RECONNECT_DELAY;
                        return;
                    }

                    if (!hasOpened && event.code === ABNORMAL_CLOSE_CODE) {
                        reconnectDelayRef.current = MAX_RECONNECT_DELAY;
                        handshakeRetrySuppressedUntil = Date.now() + HANDSHAKE_RETRY_SUPPRESSION_MS;
                        return;
                    }

                    // Don't reconnect if explicitly closed or disabled
                    if (!enabled || event.code === 1000) {
                        return;
                    }

                    // Reconnect with exponential backoff
                    reconnectTimeoutRef.current = setTimeout(() => {
                        connectSocket();
                    }, reconnectDelayRef.current);

                    // Double the delay for next attempt (up to max)
                    reconnectDelayRef.current = Math.min(
                        reconnectDelayRef.current * 2,
                        MAX_RECONNECT_DELAY
                    );
                };

                wsRef.current = ws;
            } catch (e) {
                console.error('[Dashboard WS] Failed to connect:', e);
            }
        }

        isActiveRef.current = true;
        if (enabled && user) {
            connectSocket();
        }

        return () => {
            isActiveRef.current = false;
            if (reconnectTimeoutRef.current) {
                clearTimeout(reconnectTimeoutRef.current);
            }
            if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
                manualCloseRef.current = true;
                wsRef.current.close(1000, 'Component unmounted');
                wsRef.current = null;
            }
        };
    }, [enabled, queryClient, user]);

    return {
        isConnected,
    };
}
