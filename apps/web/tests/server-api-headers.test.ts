import { describe, expect, it } from 'vitest'

import {
    buildServerApiHeaders,
    buildServerSessionApiHeaders,
    getRequestOrigin,
} from '../lib/server-api-headers'

describe('buildServerApiHeaders', () => {
    it('copies forwarded headers from the current request', () => {
        const source = new Headers({
            'x-forwarded-for': '203.0.113.10, 34.54.23.120',
            'x-forwarded-host': 'ewi.surrogacyforce.com',
            'x-forwarded-proto': 'https',
        })

        const headers = buildServerApiHeaders(source, {
            'content-type': 'application/json',
        })

        expect(headers.get('content-type')).toBe('application/json')
        expect(headers.get('x-forwarded-for')).toBe('203.0.113.10, 34.54.23.120')
        expect(headers.get('x-forwarded-host')).toBe('ewi.surrogacyforce.com')
        expect(headers.get('x-forwarded-proto')).toBe('https')
    })

    it('omits missing forwarded headers', () => {
        const headers = buildServerApiHeaders(new Headers())

        expect(headers.get('x-forwarded-for')).toBeNull()
        expect(headers.get('x-forwarded-host')).toBeNull()
        expect(headers.get('x-forwarded-proto')).toBeNull()
    })
})

describe('getRequestOrigin', () => {
    it('uses the forwarded host and protocol of the browser request', () => {
        const source = new Headers({
            host: 'crm-web-abc.a.run.app',
            'x-forwarded-host': 'ewi.surrogacyforce.com, proxy.internal',
            'x-forwarded-proto': 'https',
        })

        expect(getRequestOrigin(source)).toBe('https://ewi.surrogacyforce.com')
    })

    it('falls back to the host header and https', () => {
        expect(getRequestOrigin(new Headers({ host: 'EWI.surrogacyforce.com' }))).toBe(
            'https://ewi.surrogacyforce.com',
        )
        expect(
            getRequestOrigin(new Headers({ host: 'localhost:3000', 'x-forwarded-proto': 'http' })),
        ).toBe('http://localhost:3000')
    })

    it('returns null for a missing or malformed host', () => {
        expect(getRequestOrigin(new Headers())).toBeNull()
        expect(getRequestOrigin(new Headers({ host: 'evil.com/path' }))).toBeNull()
        expect(getRequestOrigin(null)).toBeNull()
    })
})

describe('buildServerSessionApiHeaders', () => {
    it('forwards the session cookie, org hints and the page origin', () => {
        const source = new Headers({
            cookie: 'crm_session=token',
            host: 'ewi.surrogacyforce.com',
            'x-forwarded-proto': 'https',
            'x-org-id': 'org-1',
            'x-org-slug': 'ewi',
            'x-org-name': 'EWI',
        })

        const headers = buildServerSessionApiHeaders(source, { 'content-type': 'application/json' })

        expect(headers.get('cookie')).toBe('crm_session=token')
        expect(headers.get('origin')).toBe('https://ewi.surrogacyforce.com')
        expect(headers.get('x-org-id')).toBe('org-1')
        expect(headers.get('x-org-slug')).toBe('ewi')
        expect(headers.get('x-org-name')).toBe('EWI')
        expect(headers.get('content-type')).toBe('application/json')
    })

    it('does not add session headers the request did not carry', () => {
        const headers = buildServerSessionApiHeaders(new Headers())

        expect(headers.get('cookie')).toBeNull()
        expect(headers.get('origin')).toBeNull()
    })
})
