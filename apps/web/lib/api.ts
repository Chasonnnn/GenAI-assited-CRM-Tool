/**
 * API client for backend communication.
 * Handles credentials (cookies), error responses, and rate limiting.
 */

import { getCsrfHeaders } from '@/lib/csrf';
import { getApiBase } from '@/lib/api-base';
import { toast } from '@/components/ui/toast';
import { reportSessionExpired } from '@/lib/session-expiry';

const API_BASE = getApiBase();

/** One FastAPI/Pydantic validation item: `path` is `loc` without its source segment ("body"). */
export type ApiValidationIssue = {
    path: string;
    message: string;
};

export class ApiError extends Error {
    constructor(
        public status: number,
        public statusText: string,
        message?: string,
        public issues: ApiValidationIssue[] = []
    ) {
        super(message || `${status} ${statusText}`);
        this.name = 'ApiError';
    }
}

export class RateLimitError extends ApiError {
    constructor(public retryAfter: number | null) {
        super(429, 'Too Many Requests', 'Rate limit exceeded');
        this.name = 'RateLimitError';
    }
}

export function parseApiErrorPayload(payload: unknown): string | undefined {
    if (!payload || typeof payload !== 'object') return undefined;

    const { detail, message } = payload as { detail?: unknown; message?: unknown };
    if (Array.isArray(detail)) {
        const validationMessages: string[] = [];
        for (const item of detail) {
            if (!item || typeof item !== 'object') continue;
            const { loc, msg } = item as { loc?: unknown; msg?: unknown };
            if (typeof msg !== 'string') continue;
            const path = Array.isArray(loc)
                ? loc.slice(1).filter((part): part is string => typeof part === 'string').join('.')
                : '';
            validationMessages.push(path ? `${path}: ${msg}` : msg);
        }
        return validationMessages.length > 0 ? validationMessages.join('; ') : undefined;
    }
    if (typeof detail === 'string') return detail;
    if (typeof message === 'string') return message;
    return undefined;
}

export function parseApiValidationIssues(payload: unknown): ApiValidationIssue[] {
    if (!payload || typeof payload !== 'object') return [];

    const { detail } = payload as { detail?: unknown };
    if (!Array.isArray(detail)) return [];

    const issues: ApiValidationIssue[] = [];
    for (const item of detail) {
        if (!item || typeof item !== 'object') continue;
        const { loc, msg } = item as { loc?: unknown; msg?: unknown };
        if (typeof msg !== 'string') continue;
        const path = Array.isArray(loc)
            ? loc
                .slice(1)
                .filter((part): part is string | number => typeof part === 'string' || typeof part === 'number')
                .join('.')
            : '';
        issues.push({ path, message: msg });
    }
    return issues;
}

interface RequestOptions extends Omit<RequestInit, 'body'> {
    body?: unknown;
    /** The call checks whether a session exists (the session probe), so a 401 is an answer, not an expired session. */
    expectUnauthorized?: boolean;
}

function parseRetryAfter(header: string | null): number | null {
    if (!header) return null;

    const asInt = Number(header);
    if (Number.isFinite(asInt)) {
        return Math.max(0, Math.floor(asInt));
    }

    const dateMs = Date.parse(header);
    if (!Number.isNaN(dateMs)) {
        const diffSeconds = Math.ceil((dateMs - Date.now()) / 1000);
        return Math.max(0, diffSeconds);
    }

    return null;
}

async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
    const { body, headers: customHeaders, expectUnauthorized = false, ...rest } = options;

    // Check if body is FormData - don't set Content-Type (browser sets multipart boundary)
    const isFormData = body instanceof FormData;

    // A GET with either header is not a CORS "simple request", so the browser sends an
    // OPTIONS preflight before it. The API checks CSRF on mutations only.
    const isRead = (rest.method ?? 'GET') === 'GET';
    const headers: HeadersInit = {
        ...(!isRead && getCsrfHeaders()),
        ...(body !== undefined && !isFormData && { 'Content-Type': 'application/json' }),
        ...customHeaders,
    };

    const config: RequestInit = {
        credentials: 'include', // Send cookies
        headers,
        ...rest,
    };

    if (body !== undefined) {
        // Don't JSON.stringify FormData - pass it directly
        config.body = isFormData ? (body as FormData) : JSON.stringify(body);
    }

    const response = await fetch(`${API_BASE}${path}`, config);

    // Handle rate limiting (429)
    if (response.status === 429) {
        const retryAfterSeconds = parseRetryAfter(response.headers.get('Retry-After'));

        // Show toast for user feedback
        const waitMessage = retryAfterSeconds
            ? `Please wait ${retryAfterSeconds} seconds.`
            : 'Please try again later.';
        toast.error(`Too many requests. ${waitMessage}`);

        throw new RateLimitError(retryAfterSeconds);
    }

    if (response.status === 401 && !expectUnauthorized) {
        reportSessionExpired();
    }

    if (!response.ok) {
        let message: string | undefined;
        let issues: ApiValidationIssue[] = [];
        try {
            const err = await response.json();
            message = parseApiErrorPayload(err);
            issues = parseApiValidationIssues(err);
        } catch {
            // Ignore JSON parse errors
        }

        throw new ApiError(response.status, response.statusText, message, issues);
    }

    // Handle 204 No Content
    if (response.status === 204) {
        return undefined as T;
    }

    return response.json();
}

// Convenience methods
const api = {
    get: <T>(path: string, options?: RequestOptions) =>
        request<T>(path, { method: 'GET', ...options }),

    post: <T>(path: string, body?: unknown, options?: RequestOptions) =>
        request<T>(path, { method: 'POST', body, ...options }),

    put: <T>(path: string, body?: unknown, options?: RequestOptions) =>
        request<T>(path, { method: 'PUT', body, ...options }),

    patch: <T>(path: string, body?: unknown, options?: RequestOptions) =>
        request<T>(path, { method: 'PATCH', body, ...options }),

    delete: <T>(path: string, options?: RequestOptions) =>
        request<T>(path, { method: 'DELETE', ...options }),

    /**
     * Upload files via FormData.
     * Automatically handles multipart encoding.
     */
    upload: <T>(path: string, formData: FormData, options?: Omit<RequestOptions, 'body'>) =>
        request<T>(path, { method: 'POST', body: formData, ...options }),
};

export default api;
