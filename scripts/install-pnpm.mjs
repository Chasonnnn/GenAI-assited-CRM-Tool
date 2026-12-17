#!/usr/bin/env node
// Installs the pnpm release that apps/web/package.json pins, for the web image and CI.
// Node 25 and later ship no Corepack. The archive must match the pinned SHA-256 digest
// before it is unpacked. The linux-x64 digest is the one that mise.lock records.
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
const response = await fetch(url)
if (!response.ok) {
    console.error(`Download of pnpm ${PNPM_VERSION} failed with HTTP ${response.status}.`)
    process.exit(1)
}
const archive = Buffer.from(await response.arrayBuffer())
const actual = createHash("sha256").update(archive).digest("hex")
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
