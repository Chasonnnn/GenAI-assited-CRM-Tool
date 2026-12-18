import { readdirSync, readFileSync } from "node:fs"
import path from "node:path"
import { describe, expect, it } from "vitest"

const ROOT = path.resolve(import.meta.dirname, "..")
const SOURCE_DIRS = ["app", "components", "hooks", "lib"]

function sourceFiles(dir: string): string[] {
    return readdirSync(dir, { withFileTypes: true }).flatMap((entry) => {
        const full = path.join(dir, entry.name)
        if (entry.isDirectory()) return entry.name === "node_modules" ? [] : sourceFiles(full)
        return /\.(ts|tsx)$/.test(entry.name) ? [full] : []
    })
}

describe("query polling", () => {
    it("gives every refetchInterval through pollingInterval so polling stops on 401 and 403", () => {
        const offenders: string[] = []
        for (const dir of SOURCE_DIRS) {
            for (const file of sourceFiles(path.join(ROOT, dir))) {
                const text = readFileSync(file, "utf8")
                for (const match of text.matchAll(/refetchInterval\s*:\s*/g)) {
                    const rest = text.slice((match.index ?? 0) + match[0].length)
                    if (!rest.startsWith("pollingInterval(")) {
                        const line = text.slice(0, match.index).split("\n").length
                        offenders.push(`${path.relative(ROOT, file)}:${line}`)
                    }
                }
            }
        }
        expect(offenders).toEqual([])
    })
})
