import { defineConfig } from 'vitest/config'
import react from '@vitejs/plugin-react'
import { readFile } from 'node:fs/promises'
import path from 'path'
import type { Plugin } from 'vite'

// react-simple-maps 5 ships source maps without its sources. Vitest transforms the package, so
// Vite warns that the maps point to missing files. Load that package's code without the map link.
const reactSimpleMapsWithoutSourceMaps: Plugin = {
    name: 'react-simple-maps-without-source-maps',
    enforce: 'pre',
    async load(id) {
        const [file = id] = id.split('?', 1)
        if (!/\/node_modules\/react-simple-maps\/dist\/.+\.js$/.test(file)) return null
        const code = await readFile(file, 'utf8')
        return code.replace(/\n\/\/# sourceMappingURL=\S+\s*$/, '\n')
    },
}

export default defineConfig({
    plugins: [react(), reactSimpleMapsWithoutSourceMaps],
    test: {
        environment: 'jsdom',
        // The shared location mock is not VM-compatible. Workers reuse one environment and the
        // dependency module cache; tests/reset-file-state.ts restores per-file state.
        pool: 'forks',
        isolate: false,
        fsModuleCache: true,
        globals: true,
        alias: {
            '@': path.resolve(import.meta.dirname, './'),
        },
        // Per-file state reset, then shared browser polyfills and cleanup.
        setupFiles: ['./tests/reset-file-state.ts', './tests/setup.ts'],
        coverage: {
            provider: 'v8',
            include: [
                'app/**/*.{ts,tsx}',
                'components/**/*.{ts,tsx}',
                'hooks/**/*.{ts,tsx}',
                'lib/**/*.{ts,tsx}',
                'proxy.ts',
                'instrumentation-client.ts',
                'next.config.js',
            ],
            exclude: ['**/*.d.ts'],
            reporter: ['text-summary', 'json-summary', 'json'],
            thresholds: {
                lines: 62.07,
                statements: 60.04,
                branches: 57.05,
                functions: 52.11,
            },
        },
        exclude: [
            '**/node_modules/**',
            '**/dist/**',
        ],
    },
})
