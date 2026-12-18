const FORWARDED_HEADER_NAMES = ['x-forwarded-for', 'x-forwarded-host', 'x-forwarded-proto'];
const SESSION_HEADER_NAMES = ['cookie', 'x-org-id', 'x-org-slug', 'x-org-name'];
const HOST_RE = /^[a-z0-9.-]+(:\d{1,5})?$/i;

type HeaderSource = Pick<Headers, 'get'> | null | undefined;

export function buildServerApiHeaders(
    source: HeaderSource,
    init: HeadersInit = {},
): Headers {
    const headers = new Headers(init);

    if (!source) {
        return headers;
    }

    for (const headerName of FORWARDED_HEADER_NAMES) {
        const value = source.get(headerName);
        if (value) {
            headers.set(headerName, value);
        }
    }

    return headers;
}

function firstValue(value: string | null): string {
    return value?.split(',')[0]?.trim() ?? '';
}

/** The page origin the browser used for this request, as the browser's own API calls send it. */
export function getRequestOrigin(source: HeaderSource): string | null {
    if (!source) return null;
    const host = firstValue(source.get('x-forwarded-host')) || firstValue(source.get('host'));
    if (!host || !HOST_RE.test(host)) return null;
    const proto = firstValue(source.get('x-forwarded-proto')).toLowerCase();
    const scheme = proto === 'http' || proto === 'https' ? proto : 'https';
    return `${scheme}://${host.toLowerCase()}`;
}

/**
 * Headers for a server-side API call made for the signed-in browser request: the session
 * cookie, the org hint headers, and the page Origin. The API ties a session to its tenant
 * host by Origin when the request reaches the shared API host, so a call without it gets 403.
 */
export function buildServerSessionApiHeaders(
    source: HeaderSource,
    init: HeadersInit = {},
): Headers {
    const headers = buildServerApiHeaders(source, init);
    if (!source) return headers;

    for (const headerName of SESSION_HEADER_NAMES) {
        const value = source.get(headerName);
        if (value) {
            headers.set(headerName, value);
        }
    }
    const origin = getRequestOrigin(source);
    if (origin) {
        headers.set('origin', origin);
    }

    return headers;
}
