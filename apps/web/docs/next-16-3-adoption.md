# Next.js 16.3 adoption

Next.js is pinned to 16.5.3. React is on 19.3.1. TypeScript uses the supported split toolchain described below.

## Package maturation gate

The repository's 24-hour `minimumReleaseAge` policy accepts the frozen 16.3.8 lockfile. The temporary release-age exclusions have been removed. The [2026-10-01 follow-up](../../../output/dependency-modernization-20261001/follow-up.md) records the 16.3.8 frontend checks and production-build verification.

## Production defaults

The production-safe profile keeps all three experimental adoption switches off:

- `NEXT_ENABLE_INSTANT_NAVIGATIONS`
- `NEXT_EXPERIMENTAL_OFFLINE_RETRY`
- `NEXT_EXPERIMENTAL_RUST_REACT_COMPILER`

Do not enable in production until the corresponding gate below passes. These are build-time switches, so changing one requires a new web image.

## Production bundler boundary

Production builds use Turbopack through `next build`, the same bundler as development. The stable React Compiler (Babel) stays enabled.

Next 16.3 needed a Webpack fallback: `next build --debug-build-paths=app/health/route.ts` stalled in Turbopack with `reactCompiler: true`. On 16.5.3 the same command compiles in about 2 s. It then fails type checking, because `typedRoutes` sees only the selected route; use a full build as the release check.

Turbopack stores its cache in `.next/cache/turbopack`, which CI and the web Dockerfile already restore. To inspect bundles, run `pnpm run analyze` ([Next.js bundle analyzer](https://nextjs.org/docs/app/guides/package-bundling)); it replaces the Webpack-only `@next/bundle-analyzer` plugin.

If a Turbopack-only defect appears, `next build --webpack` remains available as a fallback.

## Instant Navigations and Cache Components

Use `NEXT_ENABLE_INSTANT_NAVIGATIONS=true` only in an isolated build. It enables Cache Components and Partial Prefetching together.

The first full production-prerender audit found 17 production-prerender blockers:

- `/intended-parents/[id]`
- `/settings/integrations/meta/forms/[id]`
- `/surrogates/[id]`
- `/surrogates/[id]/ai`
- `/surrogates/[id]/application`
- `/surrogates/[id]/emails`
- `/surrogates/[id]/history`
- `/surrogates/[id]/interviews`
- `/surrogates/[id]/journey`
- `/surrogates/[id]/notes`
- `/surrogates/[id]/profile`
- `/surrogates/[id]/tasks`
- `/tickets/[ticketId]`
- `/book/preview`
- `/book/self-service/[orgId]/manage/[token]`
- `/invite/[id]`
- `/ops/agencies/[orgId]`

The first route-family preparation covers `/intended-parents/[id]`. Its generic loading shell contains no tenant-derived data. Authenticated browser QA verified that the owning tenant can navigate to a real intended-parent record while a second tenant receives `404` for the record and all related endpoints.

This route is not ready to activate in production. Next rejects an `instant` route export while Cache Components is disabled, so the activation flag is intentionally not committed. The shared authenticated layout still exports `dynamic = "force-dynamic"` and `revalidate = 0`, which are incompatible with Cache Components. After removing those global blockers, the opt-in Webpack build also fails inside Next 16.3 because `React.unstable_postpone` is unavailable. Other routes retain independent prerender blockers, including `/ops/agencies/[orgId]` and `/book/preview`.

Migrate one route family at a time. Preserve `organization_id` scoping at every request boundary, never place tenant or token-derived data in a shared `use cache` scope, and require an authenticated cross-organization navigation test before removing an opt-out. A production build, Linux image build, and browser navigation smoke test must pass before this switch can be promoted.

Trade-off: leaving the switch off defers App Shell and Partial Prefetching gains, but preserves the current tenant-safe rendering behavior while the global semantic change is audited.

## Offline recovery

`NEXT_EXPERIMENTAL_OFFLINE_RETRY=true` enables Next's experimental retry behavior for soft navigations, prefetches, and Server Actions. Direct `fetch` calls and React Query retain their own policies. The UI integration should use `useOffline` from `next/offline`; it must not replace `window.fetch` globally.

Promote only after authenticated browser checks cover losing and restoring connectivity during a navigation and a reviewed mutation. A full page reload still requires the network, and replaying a mutation carries duplicate-submission risk if its server-side operation is not idempotent.

Current audit: the opt-in build did not complete its compile phase within the local verification window and was stopped. Treat that as a failed promotion gate, not as proof of runtime safety.

## Rust React compiler

`NEXT_EXPERIMENTAL_RUST_REACT_COMPILER=true` selects the Turbopack-only experimental compiler while keeping the stable React compiler enabled. Keep it off by default until a clean production build, complete frontend suite, and repeatable build-time comparison show a benefit.

On 16.5.3 the opt-in build completes; the earlier panic on `app/globals.css` is gone. Across four alternating clean builds its median was 29 s, against 33 s for the stable compiler, with overlapping ranges and about 16% more CPU time. Next still labels it experimental, so it stays off.

## TypeScript 7 split toolchain

The standalone application type-check uses TypeScript 7's native CLI, while Next's built-in checker and other JavaScript compiler-API consumers retain the TypeScript 6 compatibility package:

```json
{
  "@typescript/native": "npm:typescript@7.1.2",
  "typescript": "npm:@typescript/typescript6@6.0.2"
}
```

`pnpm run typecheck` generates Next route types and invokes the native `tsc` binary. Source-scanning tests resolve the `typescript` package name to the TypeScript 6 API. The compatibility package is version 6.0.2; its compiler and API report version 6.0.3.

Next 16.3 resolves the `typescript` package name directly during a production build and recognizes the compatibility package's `tsc6` executable. Enabling `experimental.useTypeScriptCli` under this alias layout would run the TypeScript 6 CLI, not the native TypeScript 7 CLI. Keep `experimental.useTypeScriptCli: false` to retain Next's JavaScript API checker and its diagnostic handling; the separate `typecheck` command provides native application checking. Docker builds currently run the API checker through `pnpm build`.

TypeScript 7 enables stable type ordering by default. Compare compatibility diagnostics with the same ordering after route generation:

```sh
cd apps/web
mise exec -- pnpm run typecheck
mise exec -- pnpm run typecheck:compat --stableTypeOrdering --incremental false
```

For continuous native application checking after route generation:

```sh
mise exec -- pnpm exec tsc --noEmit --watch
```

The application project excludes test files. The separate `tests/tsconfig.json` is checked by `pnpm run typecheck:tests`, included in both `pnpm run check` and CI. The remaining diagnostics from the September 30 audit were resolved before this gate was added. The October 4 local frontend check passed application types, test types, lint, and 3,037 tests.

Retain the compatibility alias until Next's checker and source-scanning tests support TypeScript 7's API. Oxlint's type-aware rules use `oxlint-tsgolint`, which does not need the alias. Carrying both compiler packages preserves Next build validation while the application check uses the native compiler. The split follows [Microsoft's side-by-side guidance](https://devblogs.microsoft.com/typescript/announcing-typescript-7-0/); Next's checker selection follows [its TypeScript CLI contract](https://nextjs.org/docs/app/api-reference/config/next-config-js/useTypeScriptCli).
