# Surrogacy Force Platform

**Version:** 0.91.91 <!-- x-release-please-version -->

A modern, multi-tenant platform for surrogacy agencies. Manage surrogates, intended parents, egg donors, and sperm donors with configurable workflows, matching, automation, and full auditability.

---

## Current Status

- Auth, org setup, and multi-tenancy
- Surrogates, intended parents, egg donors, sperm donors, and matches
- Custom fields, intake form builder, and public/embeddable forms
- Surrogate journey timelines, contact attempts, and automated reminders
- Tasks, notes, attachments, and notifications
- Calendar, booking links, and self-service reschedule/cancel flows
- Queue management, bulk operations, mass edit, and filter persistence
- Status-change approval requests
- Automation workflows, email campaigns, and approval flows
- AI assistant, AI Studio (social drafts), AI Focus, and interview transcription/summarization
- Interviews with versioned transcripts, notes, and PDF/JSON export
- Analytics dashboards (funnel, KPIs, per-user, Meta ad spend) with PDF export
- Ticketing inbox with Gmail journal sync, compose, and replies
- Compliance: retention policies, legal holds, PHI-access auditing, and attachment malware scanning
- Ops console for agencies, templates, and integration alerts
- Integrations: Google OAuth SSO, Google Calendar, Gmail, Google Tasks, Zoom, Meta Lead Ads (+ Conversions API & CRM Dataset), Zapier, Resend, Duo + TOTP MFA, Gemini/Vertex AI, ClamAV, S3/GCS storage, Sentry, OpenTelemetry

---

## Release and Deploy Flow

- Merge changes into `main` to let Release Please evaluate the next release.
- Release Please opens and merges a release PR, then creates a version tag like `surrogacy-crm-platform-v0.91.31`.
- Cloud Build deploy triggers listen for those version tags (matching `^surrogacy-crm-platform-v.*$`), not arbitrary GitHub release objects.

---

## Key Features

### Core CRM
- Pipeline-driven surrogate and intended parent lifecycles, plus separate egg-donor and sperm-donor pipelines with stage history
- Donor records with `D10001+` identifiers, education, profile photos, notes, attachments, tasks, and archive/restore
- Match lifecycle tracking with approvals and coordination
- Custom fields that extend surrogate and intended-parent records with configurable typed fields
- Configurable intake forms via a form builder, with versioning, public applicant-facing forms, embeddable iframe forms, donor subtype routing, and required donor profile photos
- Surrogate journey timeline aggregating the full record lifecycle
- Contact attempts logging with automated follow-up reminders
- Status-change approval requests reviewed before they take effect
- Tasks, notes, and attachments tied to records with audit trails
- Queue-based assignment with claim and release to balance workload
- Bulk import (reusable templates, AI-assisted column mapping, format detection) and developer-scoped mass edit
- Ticket inbox linked to surrogate records for inbound and outbound conversations

### Automation and Campaigns
- Workflow engine with event triggers, conditions, and approvals
- AI-generated workflows from natural-language descriptions (with validation)
- Campaigns with recipient segmentation and suppression lists
- Email templates with variable rendering and delivery logging
- Email open/click tracking for campaign analytics

### AI
- AI assistant with chat history, suggested actions, and approval gates
- AI Focus: one-shot summarize-a-surrogate, draft typed emails, analyze the dashboard, and generate email templates (SSE streaming)
- AI Studio: org-scoped social-media draft content and images via bring-your-own-key, saved as previews and never auto-posted
- AI Schedule parsing of free-text notes into proposed tasks
- AI usage analytics tracking token consumption and cost (by model, daily, top users)
- Per-org bring-your-own-key (BYOK) AI settings with write-only keys, model selection, and an explicit user consent gate
- PII anonymization applied before any AI provider call, rehydrated in responses
- AI never auto-sends or auto-posts; all drafts require human action

### Interviews
- Record surrogate interviews with versioned TipTap transcripts and threaded notes
- Audio/video attachments with AI-powered transcription (Gemini/Vertex)
- AI summarization per interview and across all of a surrogate's interviews
- PDF and JSON export

### Inbox and Email
- Gmail journal ingestion with ticket threading, surrogate linking, and reply flows
- Resend as a first-class campaign, workflow, and transactional/system email provider (with delivery webhooks)
- Email-safe HTML signature rendering from org branding and user profile data

### Analytics
- Org analytics for surrogate volume, status, source, and state distribution
- Conversion funnel, KPIs, per-user performance, and activity feed
- Meta ad performance and spend reporting
- Server-side PDF export of profiles, journeys, interviews, and analytics

### Scheduling
- Appointment types, availability rules, and public booking links
- Token-based self-service reschedule and cancel flows for booked appointments
- Shared calendar views for cross-team coordination

### Integrations
- Google OAuth SSO and per-user Google integrations (Calendar, Gmail, Google Tasks, Cloud/Vertex)
- Google Calendar two-way sync (with push webhooks) and Gmail journal inbox (send/compose/reply via Cloud Pub/Sub push)
- Google Tasks sync for platform tasks
- Zoom meeting creation/updates with `meeting.started`/`meeting.ended` webhooks
- Meta Lead Ads import with explicit surrogate, egg-donor, or sperm-donor routing, Conversions API (CAPI) feedback, and direct Meta CRM Dataset delivery
- Zapier inbound lead webhooks and outbound stage/qualification events
- Resend email provider for campaign, workflow, and platform/system email (with delivery webhooks)
- AI powered by Google Gemini and Vertex AI (Workload Identity Federation / OIDC for keyless Vertex auth)

### Platform and Security
- Strict tenant isolation with org-scoped queries
- Role-based access control and permission checks
- MFA via TOTP (authenticator apps) and Duo Universal Prompt (with Duo Admin API reset)
- Hash-chain audit logging and encryption at rest
- PHI-access audit logging across surrogate, task, note, match, appointment, and attachment reads
- Compliance: retention policies, legal holds, purge preview/execution, and durable donor photo and Google Task erasure
- ClamAV malware scanning for uploads (signatures synced via S3-compatible storage; optional Cloud Run scan job)
- S3-compatible / Google Cloud Storage object storage for attachments
- Admin/developer config version control, org export, and org restore import
- Observability: Sentry error tracking, GCP Cloud Logging + Error Reporting, OpenTelemetry (OTLP) tracing
- Redis for distributed rate limiting

---

## Tech Stack

| Layer | Technology |
|-------|------------|
| **Frontend** | Next.js 16, React 19, TypeScript, Tailwind CSS 4, shadcn/ui |
| **Backend** | FastAPI, Pydantic v2, SQLAlchemy 2.1 |
| **Database** | PostgreSQL 18 |
| **Cache / Rate limiting** | Redis |
| **Object storage** | S3-compatible / Google Cloud Storage (boto3) |
| **AI** | Google Gemini / Vertex AI |
| **PDF export** | Playwright / Chromium |
| **Search** | PostgreSQL Full-Text Search (tsvector + GIN) |
| **Migrations** | Alembic |
| **Testing** | pytest (backend), Vitest + React Testing Library (frontend) |
| **Observability** | Sentry, GCP Cloud Logging + Error Reporting, OpenTelemetry |

---

## Project Structure

```
├── apps/
│   ├── api/                    # FastAPI backend
│   │   ├── app/
│   │   │   ├── core/           # Config, security, permissions
│   │   │   ├── db/             # ORM models, enums
│   │   │   ├── routers/        # API endpoints (thin)
│   │   │   ├── schemas/        # Pydantic DTOs
│   │   │   ├── services/       # Business logic
│   │   │   ├── jobs/           # Background job worker + handlers
│   │   │   └── utils/          # Helpers (normalization, pagination)
│   │   ├── alembic/            # Database migrations
│   │   ├── scripts/            # Seed/maintenance scripts
│   │   └── tests/              # pytest suite
│   │
│   └── web/                    # Next.js frontend
│       ├── app/
│       │   ├── (app)/          # Authenticated routes
│       │   ├── (print)/        # Printable record views (journey, case details)
│       │   ├── auth/           # Duo OAuth callback
│       │   ├── mfa/            # MFA challenge
│       │   ├── intake/         # Public intake/application forms (by org slug)
│       │   ├── book/           # Public booking + self-service manage pages
│       │   ├── embed/          # Embeddable forms + forms.v1.js loader
│       │   ├── email/          # Unsubscribe (+ RFC-8058 one-click)
│       │   ├── invite/         # Org invite acceptance
│       │   ├── login/          # Authentication
│       │   ├── ops/            # Ops console
│       │   ├── privacy/        # Privacy policy
│       │   ├── terms/          # Terms of service
│       │   └── health/         # Health endpoint
│       ├── components/         # Shared UI components
│       ├── hooks/              # Shared React hooks
│       └── lib/                # api/, constants/, context/, forms/, hooks/, types/, utils/
│
├── infra/terraform/            # Terraform for GCP infra
├── cloudbuild/                 # Cloud Build configs
├── docs/                       # Documentation
├── scripts/                    # Utilities (stage map generator, etc.)
├── deployment.md               # Manual deploy notes
├── post-deployment.md          # Post-deploy checklist
└── docker-compose.yml          # PostgreSQL for development
```

---

## Getting Started

### Prerequisites

- **Node.js** 26.15.0
- **pnpm** 12.29.0 (pinned via `packageManager`; mise installs it from `mise.lock`)
- **Python** 3.14.9
- **uv** 0.13.5 (Python package manager)
- **Docker** + Docker Compose

### Amp orbs

`.agents/setup` installs the locked mise toolchains, frozen backend/test and frontend
dependencies, PostgreSQL 18, and Playwright Chromium. Amp caches this filesystem for
fresh orbs; warm setup checks the existing installs. `.agents/resume` only checks
that dependencies are present. Use `mise exec -- <command>` within the checkout to
select the pinned runtimes regardless of the invoking shell's `PATH`.

Setup preserves existing environment files and copies `apps/api/.env.example` only
when `.env` is absent. It does not provision integration credentials, seed users,
run migrations, or start application services. Configure credentials only when a
task needs them; never bake them into setup or the shared snapshot.

For database QA, use the installed PostgreSQL instead of Docker. Start it on demand
with Amp's supervisor (the durability settings below are for disposable orb data):

```bash
amp orb service start crm-db --port 5432 --command 'sudo -u postgres /usr/lib/postgresql/18/bin/postgres -D /var/lib/postgresql/18/main -c config_file=/etc/postgresql/18/main/postgresql.conf -c fsync=off -c synchronous_commit=off'
# Wait for readiness before setting the disposable local cluster's password:
until pg_isready -h 127.0.0.1 -p 5432; do sleep 1; done
sudo -u postgres psql -h /var/run/postgresql -d postgres -c "ALTER USER postgres PASSWORD 'postgres'"
apps/api/run_tests.sh tests/test_analytics.py
```

The test helper creates, migrates, and drops its own database on each invocation.
These commands target the orb's disposable local cluster, not a database from
project secrets. Stop it after QA with `amp orb service stop crm-db`.
Redis and external integrations are not needed for the normal test suite.

### 1) Start Database

```bash
docker compose up -d db
```

PostgreSQL runs on `localhost:5432` (database: `crm`, user: `postgres`, password: `postgres`).

### 2) Setup Backend

```bash
cd apps/api

# Install dependencies
uv sync --extra test

# Configure environment
cp .env.example .env
# Edit .env with your settings

# Run migrations
uv run -m alembic upgrade head

# Bootstrap first organization
uv run -m app.cli create-org --name "Your Agency" --slug "agency" --admin-email "admin@agency.com"

# Start server
uv run -- uvicorn app.main:app --reload --port 8000
```

API: `http://localhost:8000` | Docs: `http://localhost:8000/docs`

### 3) Run Background Worker

```bash
cd apps/api
uv run -- python -m app.worker
```

Run this in a second terminal while developing features that use queued/background jobs
(for example Gmail sync/ticketing, campaign sends, AI jobs, interview transcription, attachment
scanning, reminders, and scheduled automations). The deployed worker container runs the
HTTP-wrapped variant `python -m app.worker_service`.

### 4) Setup Frontend

```bash
cd apps/web

# Install dependencies
pnpm install

# Configure environment
echo "NEXT_PUBLIC_API_BASE_URL=http://localhost:8000" > .env.local

# Start dev server
pnpm dev
```

Frontend: `http://localhost:3000`

---

## Environment Variables

- **Backend**: see `apps/api/.env.example` for the full list.
- **Frontend**: `apps/web/.env.local`

Minimum backend vars for local dev:

```env
ENV=dev
DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/crm
JWT_SECRET=change-this-in-production-minimum-32-characters
DEV_SECRET=local-dev-secret-change-me
FERNET_KEY=<generated>
DATA_ENCRYPTION_KEY=<generated>
PII_HASH_KEY=<generated>
```

Frontend:

```env
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
```

---

## Local Development Setup

### Dev Login-As (Skip Google OAuth)

1) Set `DEV_SECRET` in `apps/api/.env` and start the API.

2) Seed a test org and users:
```bash
curl -s -X POST http://localhost:8000/dev/seed \
  -H "X-Dev-Secret: $DEV_SECRET"
```

3) Use a returned `user_id` to log in from the browser:
```js
await fetch("http://localhost:8000/dev/login-as/<user_id>", {
  method: "POST",
  headers: { "X-Dev-Secret": "<your dev secret>" },
  credentials: "include",
}).then((r) => r.json())
```

Note: `curl -i` against `/dev/login-as/<user_id>` is useful for inspecting `Set-Cookie`, but it does not log your browser in.

### Database Reset & Seed

```bash
# 1) Reset database (removes all data)
docker compose down -v && docker compose up -d db

# 2) Run migrations
cd apps/api
uv run -m alembic upgrade head

# 3) Seed test org and users
curl -s -X POST http://localhost:8000/dev/seed \
  -H "X-Dev-Secret: $DEV_SECRET"

# 4) High-volume fixture seed (deterministic by default)
SEED_RANDOM_SEED=20260224 \
SEED_SURROGATES=500 \
SEED_INTENDED_PARENTS=10 \
SEED_MATCH_MODE=balanced \
SEED_MATCH_COUNT=30 \
SEED_ACTIVITY_MODE=rich_core \
uv run -m scripts.seed_mock_data
```

`/dev/seed` now returns one user per role:
- `admin@test.com`
- `intake@test.com`
- `specialist@test.com` (case manager)
- `developer@test.com`

`seed_mock_data` prints a machine-readable `SEED_SUMMARY {...}` payload that includes:
- stage/status/match counts
- activity/history totals
- `login_as_user_ids` for browser `POST /dev/login-as/<user_id>`

### Required Encryption Keys

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Required:
- `FERNET_KEY`
- `DATA_ENCRYPTION_KEY`
- `PII_HASH_KEY`

Optional/conditional:
- `VERSION_ENCRYPTION_KEY` (config version snapshots; falls back to `META_ENCRYPTION_KEY` if empty)
- `META_ENCRYPTION_KEY` (Meta Lead Ads integration)

---

## Testing

### Backend
```bash
cd apps/api
./run_tests.sh                             # Full suite, serially
./run_tests.sh tests/test_analytics.py -x   # Focused loop; forwards pytest arguments
```

Requires mise and a running local cluster (Docker Compose or the orb command above).
Without host PostgreSQL client tools, the helper runs them in the `crm_db` container
(override with `TEST_DB_CONTAINER`). The helper uses `127.0.0.1:5432` with the local
`postgres` credentials, ignoring inherited `DATABASE_URL` and libpq service settings.
Set `TEST_DATABASE_PORT` for a different local port. Each invocation gets a unique
database, including concurrent worktrees; normal exit, test failure, and handled
signals trigger cleanup. Do not point that local port at a shared database tunnel.

For an already-migrated disposable database, use
`mise exec -- uv run -m pytest -v <tests>` with an explicitly configured `DATABASE_URL`.
Do not run the entire suite with xdist against one database: migration, outbox,
and OPS CLI global-count tests require serial execution. CI documents the parallel-safe split.

CI runs pytest with coverage (`--cov=app --cov-branch`) and enforces a separate `alembic check`
migration-drift gate.

### Frontend
```bash
cd apps/web
mise exec -- pnpm test                 # Vitest suite
mise exec -- pnpm test tests/forms-shared-intake.test.tsx
mise exec -- pnpm test:watch           # Watch mode
mise exec -- pnpm check                # Typecheck + lint + the same Vitest suite
```

`test:all` aliases `test`; there is no separate integration or browser E2E suite.
Vitest uses jsdom's per-environment browser storage, not Node's filesystem-backed
experimental localStorage, so concurrent checkouts do not share a storage file.

> Note: CI and local development both use `postgres:18.1` (see `docker-compose.yml`).

---

## Deployment

- Terraform: `infra/terraform/README.md`
- GCP Cloud Build + Cloud Run: `docs/gcp-oidc-deploy.md`
- Manual checklist: `deployment.md`
- Post-deploy checklist: `post-deployment.md`

### Health Endpoints
- API liveness: `/health/live`
- API readiness: `/health/ready`
- API (legacy alias to readiness): `/health`
- Web health: `/health`
- Worker service health: `/health`

---

## License

Licensed under the PolyForm Noncommercial 1.0.0 license. See `LICENSE`.
Commercial use requires a separate license/permission from the maintainers.

---

## Contributing

See `agents.md` for contributor rules, dev workflows, and project standards.
