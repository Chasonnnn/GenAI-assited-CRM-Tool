#!/usr/bin/env node
// Installs the pnpm release that apps/web/package.json pins, for the web image and CI.
// Node 25 and later ship no Corepack. The archive must match the pinned SHA-256 digest
// before it is unpacked. The linux-x64 digest is the one that mise.lock records.
// The download stops after a bounded time and retries network errors and 5xx responses a few
// times with growing pauses. A digest mismatch fails at once: a retry cannot fix a wrong archive.
// Usage: node scripts/install-pnpm.mjs <directory>
import { execFileSync } from "node:child_process"
import { createHash } from "node:crypto"
import { mkdtempSync, rmSync, writeFileSync, mkdirSync } from "node:fs"
import { tmpdir } from "node:os"
import { join } from "node:path"

const PNPM_VERSION = "12.29.0"
const PNPM_SHA256 = {
    "linux-x64": "a53b536f534d100d1b1d7e7409495910bd52b2014a73156ae1dd463db8b61eaf",
    "linux-arm64": "62da1af9a1f23233c9871b5501cfc5ba380d985f9e584018871314d7359780e2",
}
const DOWNLOAD_ATTEMPTS = 4
const DOWNLOAD_TIMEOUT_MS = 120_000
const RETRY_DELAYS_MS = [2_000, 5_000, 10_000]

export class DownloadError extends Error {}

/** Downloads a URL. Retries network errors, timeouts and 5xx responses; other statuses fail at once. */
export async function download(
    url,
    { attempts = DOWNLOAD_ATTEMPTS, timeoutMs = DOWNLOAD_TIMEOUT_MS, retryDelaysMs = RETRY_DELAYS_MS } = {},
) {
    for (let attempt = 1; ; attempt += 1) {
        let reason
        try {
            // The signal also bounds the body read.
            const response = await fetch(url, { signal: AbortSignal.timeout(timeoutMs) })
            if (response.ok) {
                return Buffer.from(await response.arrayBuffer())
            }
            await response.body?.cancel()
            if (response.status < 500) {
                throw new DownloadError(`HTTP ${response.status}`)
            }
            reason = `HTTP ${response.status}`
        } catch (error) {
            if (error instanceof DownloadError) {
                throw error
            }
            reason = error.name === "TimeoutError" ? `no complete response in ${timeoutMs} ms` : (error.cause?.code ?? error.cause?.message ?? error.message)
        }
        if (attempt >= attempts) {
            throw new DownloadError(`${reason} after ${attempts} attempts`)
        }
        const delayMs = retryDelaysMs[Math.min(attempt - 1, retryDelaysMs.length - 1)]
        console.error(`Download attempt ${attempt} of ${attempts} failed (${reason}); retrying in ${delayMs} ms.`)
        await new Promise((resolve) => setTimeout(resolve, delayMs))
    }
}

export function sha256(buffer) {
    return createHash("sha256").update(buffer).digest("hex")
}

async function main() {
    const destination = process.argv[2]
    if (!destination) {
        console.error("Usage: node scripts/install-pnpm.mjs <directory>")
        process.exit(2)
    }

    const platform = `${process.platform}-${process.arch}`
    const expected = PNPM_SHA256[platform]
    if (!expected) {
        console.error(`No pinned digest for pnpm ${PNPM_VERSION} on ${platform}.`)
        process.exit(1)
    }

    const url = `https://github.com/pnpm/pnpm/releases/download/v${PNPM_VERSION}/pnpm-${platform}.tar.gz`
    let archive
    try {
        archive = await download(url)
    } catch (error) {
        console.error(`Download of pnpm ${PNPM_VERSION} failed: ${error.message}.`)
        process.exit(1)
    }
    const actual = sha256(archive)
    if (actual !== expected) {
        console.error(`pnpm ${PNPM_VERSION} for ${platform} has digest ${actual}; expected ${expected}.`)
        process.exit(1)
    }

    const workDir = mkdtempSync(join(tmpdir(), "install-pnpm-"))
    try {
        const archivePath = join(workDir, "pnpm.tar.gz")
        writeFileSync(archivePath, archive)
        mkdirSync(destination, { recursive: true })
        execFileSync("tar", ["-xzf", archivePath, "-C", destination])
    } finally {
        rmSync(workDir, { recursive: true, force: true })
    }
    console.log(`Installed pnpm ${PNPM_VERSION} for ${platform} in ${destination}.`)
}

if (import.meta.main) {
    await main()
}
