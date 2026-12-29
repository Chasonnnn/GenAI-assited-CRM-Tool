"""FastAPI application entry point."""

import asyncio
import logging
import re
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from threading import BoundedSemaphore
from time import perf_counter
from uuid import UUID

import anyio
from fastapi import FastAPI, HTTPException, Request, Response, status
from fastapi.concurrency import run_in_threadpool
from fastapi.exception_handlers import http_exception_handler
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from sqlalchemy import text
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.errors import ServerErrorMiddleware
from starlette.types import ASGIApp, Message, Receive, Scope, Send
from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware

from app.core import migrations as db_migrations
from app.core.compression import ResponseCompressionMiddleware
from app.core.config import settings
from app.core.csrf import CSRF_COOKIE_NAME, CSRF_HEADER, set_csrf_cookie, validate_csrf
from app.core.deps import COOKIE_NAME
from app.core.gcp_monitoring import report_exception, setup_gcp_monitoring
from app.core.protobuf_guard import apply_protobuf_json_depth_guard
from app.core.rate_limit import limiter
from app.core.redis_client import get_redis_url, get_sync_redis_client
from app.core.request_audit_context import (
    explicit_event_emitted,
    reset_request_audit_context,
    start_request_audit_context,
)
from app.core.structured_logging import (
    build_log_context,
    build_request_log_context,
    extract_request_id,
    extract_trace_id,
    log_structured_event,
    static_error_code,
)
from app.core.telemetry import HealthTelemetryMiddleware, TelemetryManager
from app.db.enums import AlertSeverity, AlertType, AuditEventType
from app.db.session import MetricsSessionLocal, SessionLocal, engine, metrics_engine
from app.routers import (
    admin_exports,
    admin_imports,
    admin_meta,
    admin_versions,
    ai,
    analytics,
    appointments,
    attachments,
    audit,
    auth,
    booking,
    calendar_bindings,
    campaigns,
    compliance,
    custom_fields,
    dashboard,
    dev,
    donors,
    email_operations,
    email_template_draft_tests,
    email_template_drafts,
    email_templates,
    forms,
    forms_public,
    import_templates,
    integrations,
    intended_parents,
    internal,
    interviews,
    invites,
    jobs,
    journey,
    mailboxes,
    match_work,
    matches,
    messaging,
    messaging_inbox,
    messaging_public,
    meta_crm_dataset,
    meta_forms,
    meta_oauth,
    metadata,
    mfa,
    monitoring,
    notes,
    notifications,
    oidc,
    ops,
    ops_cli_auth,
    ops_cli_templates,
    permissions,
    pipelines,
    platform,
    profile,
    public,
    queues,
    record_correspondence,
    record_scopes,
    resend,
    search,
    status_change_requests,
    surrogates,
    surrogates_import,
    surrogates_read,
    tasks,
    templates,
    tickets,
    tracking,
    twilio,
    unsubscribe,
    webhooks,
    workflow_metrics,
    workflows,
    zapier,
)
from app.routers import (
    settings as settings_router,
)
from app.routers import (
    websocket as ws_router,
)
from app.services import alert_service, metrics_service
from app.services.record_preservation_service import PreservationDependencyError

_metrics_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="request-metrics")
_metrics_capacity = BoundedSemaphore(1)

# ============================================================================
# GCP Monitoring (Cloud Logging + Error Reporting)
# ============================================================================

apply_protobuf_json_depth_guard()

gcp_monitoring = setup_gcp_monitoring(settings.GCP_SERVICE_NAME)
if gcp_monitoring.logging_enabled:
    logging.info("GCP Cloud Logging: enabled")
if gcp_monitoring.error_reporter:
    logging.info("GCP Error Reporting: enabled")


def _get_org_id_for_alert(request: Request) -> UUID | None:
    session = getattr(request.state, "user_session", None)
    if session and getattr(session, "org_id", None):
        return session.org_id

    token = request.cookies.get(COOKIE_NAME)
    if not token:
        return None

    try:
        from app.core.security import decode_session_token

        payload = decode_session_token(token)
        org_id = payload.get("org_id")
        return UUID(org_id) if org_id else None
    except Exception:
        return None


def _record_api_error_alert(
    request: Request,
    status_code: int,
    error_class: str | None = None,
) -> None:
    org_id = _get_org_id_for_alert(request)
    if not org_id:
        return

    route = request.scope.get("route")
    route_path = getattr(route, "path", request.url.path)
    request_id = request.headers.get("x-request-id")
    details = {
        "method": request.method,
        "path": route_path,
        "status_code": status_code,
    }
    if request_id:
        details["request_id"] = request_id

    alert_service.record_alert_isolated(
        org_id=org_id,
        alert_type=AlertType.API_ERROR,
        severity=AlertSeverity.ERROR,
        title=f"API error {status_code}: {request.method} {route_path}",
        message="Unhandled server error",
        integration_key=route_path,
        error_class=error_class,
        http_status=status_code,
        details=details,
    )


# ============================================================================
# Sentry Integration (optional, for production error tracking)
# ============================================================================

if settings.SENTRY_DSN.get_secret_value() and settings.ENV != "dev":
    from app.core.sentry import init_sentry

    init_sentry(settings.SENTRY_DSN.get_secret_value(), settings.ENV)
    logging.info("Sentry initialized for error tracking")

# ============================================================================
# FastAPI App
# ============================================================================


@asynccontextmanager
async def _application_lifespan(app: FastAPI):
    global _metrics_executor, _metrics_capacity
    from app.core.websocket import (
        manager,
        start_session_revocation_listener,
        start_websocket_event_listener,
    )

    if settings.DB_MIGRATION_CHECK or settings.DB_AUTO_MIGRATE:
        status = db_migrations.ensure_migrations(engine, settings.DB_AUTO_MIGRATE)
        if not status.is_up_to_date and not settings.DB_AUTO_MIGRATE:
            logging.error(
                "Database migrations pending at startup: current=%s head=%s",
                status.current_heads,
                status.head_revisions,
            )

    manager.set_event_loop(asyncio.get_running_loop())
    await start_session_revocation_listener()
    await start_websocket_event_listener()
    _metrics_executor.shutdown(wait=False, cancel_futures=True)
    _metrics_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="request-metrics")
    _metrics_capacity = BoundedSemaphore(1)
    try:
        yield
    finally:
        _metrics_executor.shutdown(wait=False, cancel_futures=True)
        metrics_engine.dispose()


telemetry = TelemetryManager(settings, engine, websocket_routes=("/ws/notifications",))


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with telemetry.lifespan(app):
        async with _application_lifespan(app):
            yield


app = FastAPI(
    title="Surrogacy Force API",
    description="Multi-tenant Surrogacy Force case management API",
    version=settings.VERSION,
    docs_url="/docs" if settings.is_dev else None,
    redoc_url="/redoc" if settings.is_dev else None,
    lifespan=lifespan,
    telemetry=telemetry.native_config,
)

if settings.TRUST_PROXY_HEADERS:
    app.add_middleware(ProxyHeadersMiddleware, trusted_hosts=settings.trusted_proxy_hosts)


class MutationAuditFallbackMiddleware:
    """Write the fallback audit event for a mutation that emitted no explicit event.

    The write runs in the threadpool, so a wait for a pool connection does not block
    the event loop. It runs when the handler sends the last body message: the handler
    and any streaming body are done with the request Session, and the background task
    that closes the Session and releases the request's database slot has not started.
    So one thread uses the Session at a time, and the request needs no second pooled
    connection.
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or not _is_mutation_method(scope["method"]):
            await self.app(scope, receive, send)
            return

        request = Request(scope)
        context_token = start_request_audit_context()
        status_code: int | None = None
        emitted = False

        async def emit(code: int | None) -> None:
            nonlocal emitted
            if emitted:
                return
            emitted = True
            # The shield keeps the write when the request is cancelled.
            # run_in_threadpool copies the context, so the audit dict is shared.
            with anyio.CancelScope(shield=True):
                await run_in_threadpool(_emit_mutation_fallback_audit, request, code)

        async def send_with_audit(message: Message) -> None:
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = message["status"]
            elif message["type"] == "http.response.body" and not message.get("more_body"):
                await emit(status_code)
            await send(message)

        try:
            await self.app(scope, receive, send_with_audit)
        except HTTPException as exc:
            status_code = status_code or exc.status_code
            raise
        except RateLimitExceeded:
            status_code = status_code or status.HTTP_429_TOO_MANY_REQUESTS
            raise
        except Exception:
            status_code = status_code or status.HTTP_500_INTERNAL_SERVER_ERROR
            raise
        finally:
            try:
                await emit(status_code)
            finally:
                reset_request_audit_context(context_token)


# Neither Cloud Run nor the load balancer compresses API responses. Starlette skips
# event streams, media, and responses that already set Content-Encoding (see
# utils/sse.py). Level 5 keeps most of the size reduction of the default level 9 for
# less CPU on a one-vCPU instance. This stays inside the BaseHTTPMiddleware layers:
# they turn each body into a stream, which hides its size from minimum_size.
app.add_middleware(ResponseCompressionMiddleware, minimum_size=1024, compresslevel=5)


# Innermost audit layer (only ResponseCompressionMiddleware and ProxyHeadersMiddleware, plain ASGI, sit inside it).
# A BaseHTTPMiddleware between it and the routes would forward the last body message
# before the handler's background tasks wait, so the Session close could race the
# fallback write. tests/test_middleware_off_loop.py pins this position.
app.add_middleware(MutationAuditFallbackMiddleware)


def _route_template(request: Request) -> str:
    """Return the matched route template; raw paths can hold public tokens."""
    return getattr(request.scope.get("route"), "path", None) or "unmatched"


async def _report_exception_off_loop(request: Request, exc: BaseException) -> None:
    """Report an exception from the threadpool; the Error Reporting client call is a blocking RPC.

    report_exception reads the exception from sys.exc_info(), so the worker thread
    re-raises it inside an except block. The original traceback is restored so the
    caller re-raises the exception unchanged.
    """
    original_traceback = exc.__traceback__

    def _report() -> None:
        try:
            raise exc
        except BaseException:
            report_exception(gcp_monitoring.error_reporter, request)

    try:
        await run_in_threadpool(_report)
    finally:
        exc.__traceback__ = original_traceback


# Report server errors to GCP Error Reporting when enabled.
@app.middleware("http")
async def gcp_error_reporting_middleware(request, call_next):
    try:
        response = await call_next(request)
        if response.status_code >= 500:
            session = getattr(request.state, "user_session", None)
            context = build_log_context(
                user_id=str(session.user_id) if session else None,
                org_id=str(session.org_id) if session else None,
                request_id=request.headers.get("x-request-id"),
                route=_route_template(request),
                method=request.method,
            )
            context["status_code"] = response.status_code
            logging.error("HTTP 5xx response", extra=context)
            await run_in_threadpool(
                _record_api_error_alert,
                request,
                response.status_code,
                error_class="http_response",
            )
        return response
    except HTTPException as exc:
        if exc.status_code >= 500:
            await _report_exception_off_loop(request, exc)
            session = getattr(request.state, "user_session", None)
            context = build_log_context(
                user_id=str(session.user_id) if session else None,
                org_id=str(session.org_id) if session else None,
                request_id=request.headers.get("x-request-id"),
                route=_route_template(request),
                method=request.method,
            )
            logging.exception("Unhandled HTTPException", extra=context)
            await run_in_threadpool(
                _record_api_error_alert,
                request,
                exc.status_code,
                error_class=exc.__class__.__name__,
            )
        raise
    except RateLimitExceeded:
        raise
    except Exception as exc:
        await _report_exception_off_loop(request, exc)
        session = getattr(request.state, "user_session", None)
        context = build_log_context(
            user_id=str(session.user_id) if session else None,
            org_id=str(session.org_id) if session else None,
            request_id=request.headers.get("x-request-id"),
            route=_route_template(request),
            method=request.method,
        )
        logging.exception("Unhandled exception", extra=context)
        await run_in_threadpool(
            _record_api_error_alert,
            request,
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            error_class=exc.__class__.__name__,
        )
        raise


def _record_metrics(request: Request, status_code: int, duration_ms: int) -> bool:
    """Best-effort metrics: drop on contention instead of queuing or delaying requests."""
    capacity = _metrics_capacity
    if not capacity.acquire(blocking=False):
        return False
    try:
        route = request.scope.get("route")
        session = getattr(request.state, "user_session", None)
        future = _metrics_executor.submit(
            _write_metrics,
            route=getattr(route, "path", request.url.path),
            method=request.method,
            status_code=status_code,
            duration_ms=duration_ms,
            org_id=session.org_id if session else None,
        )
        future.add_done_callback(lambda _future: capacity.release())
        return True
    except Exception:
        capacity.release()
        logging.warning("Request metrics submission failed")
        return False


def _write_metrics(
    *, route: str, method: str, status_code: int, duration_ms: int, org_id: UUID | None
) -> None:
    with telemetry.suppress_health(route):
        db = None
        try:
            db = MetricsSessionLocal()
            metrics_service.record_request(
                db=db,
                route=route,
                method=method,
                status_code=status_code,
                duration_ms=duration_ms,
                org_id=org_id,
            )
        except Exception:
            logging.warning("Request metrics write failed")
        finally:
            if db is not None:
                try:
                    db.close()
                except Exception:
                    logging.warning("Request metrics session cleanup failed")


def _is_mutation_method(method: str) -> bool:
    return method in {"POST", "PUT", "PATCH", "DELETE"}


def _to_outcome_class(status_code: int) -> str:
    if status_code >= 500:
        return "server_error"
    if status_code >= 400:
        return "client_error"
    return "success"


def _resource_policy_for_path(path: str) -> str:
    # Public form and logo assets are embedded from separate app/tenant origins.
    if path.startswith("/forms/public/"):
        return "cross-origin"
    if path.startswith("/ai/studio/assets/"):
        return "cross-origin"
    # Local attachment media is rendered by the web app from the API origin.
    # The route remains authenticated; this only permits the authorized image
    # response to render when web and API use different development ports.
    if path.startswith("/attachments/local/"):
        return "cross-origin"
    if path.startswith("/settings/organization/signature/logo/local/"):
        return "cross-origin"
    if path.startswith("/platform/email/branding/logo/local/"):
        return "cross-origin"
    return "same-origin"


def _emit_mutation_fallback_audit(request: Request, status_code: int | None) -> None:
    if status_code is None:
        return

    session = getattr(request.state, "user_session", None)
    if not session:
        return
    if explicit_event_emitted():
        return

    route = request.scope.get("route")
    route_template = getattr(route, "path", request.url.path)
    details = {
        "method": request.method,
        "path": request.url.path,
        "route_template": route_template,
        "status_code": status_code,
        "outcome_class": _to_outcome_class(status_code),
        "has_query_params": bool(request.query_params),
    }

    def _emit_with_db(db_session) -> bool:
        from app.db.models import Organization, User
        from app.services import audit_service

        org = db_session.get(Organization, session.org_id)
        if org is None:
            return False

        actor_user_id = session.user_id
        if db_session.get(User, actor_user_id) is None:
            # Degrade to system actor if user row is not visible in this session.
            actor_user_id = None

        audit_service.log_event(
            db=db_session,
            org_id=session.org_id,
            event_type=AuditEventType.API_MUTATION_FALLBACK,
            actor_user_id=actor_user_id,
            target_type="api_route",
            details=details,
            request=request,
        )
        db_session.commit()
        return True

    request_db = getattr(request.state, "request_db", None)
    if request_db is not None:
        try:
            if _emit_with_db(request_db):
                return
        except Exception:
            # Keep fallback audit best-effort and avoid impacting request lifecycle.
            pass

    db = SessionLocal()
    try:
        _emit_with_db(db)
    except Exception:
        db.rollback()
        logging.exception("Mutation fallback audit logging failed")
    finally:
        db.close()


@app.middleware("http")
async def metrics_middleware(request: Request, call_next):
    if request.url.path in {"/healthz", "/health/live"}:
        return await call_next(request)

    start = perf_counter()
    try:
        response = await call_next(request)
    except HTTPException as exc:
        duration_ms = int((perf_counter() - start) * 1000)
        _record_metrics(request, exc.status_code, duration_ms)
        raise
    except RateLimitExceeded:
        duration_ms = int((perf_counter() - start) * 1000)
        _record_metrics(request, status.HTTP_429_TOO_MANY_REQUESTS, duration_ms)
        raise
    except Exception:
        duration_ms = int((perf_counter() - start) * 1000)
        _record_metrics(request, status.HTTP_500_INTERNAL_SERVER_ERROR, duration_ms)
        raise

    duration_ms = int((perf_counter() - start) * 1000)
    _record_metrics(request, response.status_code, duration_ms)
    return response


# Enforce CSRF on state-changing requests when session cookie is present.
@app.middleware("http")
async def csrf_protection_middleware(request: Request, call_next):
    if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        # Skip CSRF for dev endpoints (protected by X-Dev-Secret instead)
        if request.url.path.startswith("/dev/"):
            pass
        elif request.cookies.get(COOKIE_NAME):
            if not validate_csrf(request):
                return JSONResponse(
                    status_code=403,
                    content={
                        "detail": (
                            "Missing or invalid CSRF token. "
                            f"Include '{CSRF_HEADER}' header matching '{CSRF_COOKIE_NAME}' cookie."
                        )
                    },
                )
    response = await call_next(request)
    if request.cookies.get(COOKIE_NAME) and not request.cookies.get(CSRF_COOKIE_NAME):
        set_csrf_cookie(response)
    return response


# Add rate limiter
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)


@app.exception_handler(StarletteHTTPException)
async def _log_client_error_code(request: Request, exc: StarletteHTTPException):
    """Record why a client error happened in the request log, when the message is log-safe."""
    if 400 <= exc.status_code < 500 and not getattr(request.state, "error_code", None):
        request.state.error_code = static_error_code(exc.detail)
    return await http_exception_handler(request, exc)


@app.exception_handler(PreservationDependencyError)
async def _preservation_conflict(request: Request, exc: PreservationDependencyError):
    return await _log_client_error_code(request, StarletteHTTPException(409, detail=str(exc)))


# CORS middleware - must be added before routers
# Tightened for production, but allow tenant subdomains.
tenant_origin_regex = None
if settings.PLATFORM_BASE_DOMAIN:
    scheme = "https?" if settings.is_dev else "https"
    tenant_origin_regex = rf"^{scheme}://([a-z0-9-]+\.)?{re.escape(settings.PLATFORM_BASE_DOMAIN)}$"

allow_origins = settings.cors_allowed_origins

# Generate 500 responses inside CORS while preserving ASGI exception propagation.
app.add_middleware(ServerErrorMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_origins,
    allow_origin_regex=tenant_origin_regex,
    allow_credentials=True,  # Required for cookies
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization", CSRF_HEADER, "X-Dev-Secret", "X-Request-ID"],
    expose_headers=["X-Request-ID", "Content-Disposition", "Content-Type"],
)


# Security headers middleware
@app.middleware("http")
async def security_headers_middleware(request: Request, call_next):
    response = await call_next(request)
    # Prevent MIME type sniffing
    response.headers["X-Content-Type-Options"] = "nosniff"
    # Protect against clickjacking
    response.headers["X-Frame-Options"] = "DENY"
    # Mitigate Spectre vulnerabilities
    response.headers["Cross-Origin-Opener-Policy"] = "same-origin"
    response.headers["Cross-Origin-Resource-Policy"] = _resource_policy_for_path(request.url.path)

    # Content Security Policy
    # In dev, allow unsafe-inline/eval for Swagger UI.
    # In prod, enforce strict restrictions (no inline scripts, no frames).
    if settings.is_dev:
        csp = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline' 'unsafe-eval'; "
            "style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data: https:; "
            "font-src 'self' data:; "
            "connect-src 'self'; "
            "frame-ancestors 'none'"
        )
    else:
        csp = "default-src 'none'; frame-ancestors 'none'"
    response.headers["Content-Security-Policy"] = csp

    # Modern privacy and security headers
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=(), payment=()"

    # HTTP Strict Transport Security (HSTS) - only in production
    if settings.is_prod:
        response.headers["Strict-Transport-Security"] = (
            "max-age=63072000; includeSubDomains; preload"
        )

    # Avoid caching API responses unless explicitly set by a handler.
    if "Cache-Control" not in response.headers:
        response.headers["Cache-Control"] = "no-store"
        response.headers["Pragma"] = "no-cache"
    return response


@app.middleware("http")
async def structured_request_logging_middleware(request: Request, call_next):
    start = perf_counter()
    request.state.request_id = extract_request_id(request)
    request.state.trace_id = extract_trace_id(request)
    status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
    response: Response | None = None

    try:
        response = await call_next(request)
        status_code = response.status_code
        return response
    except HTTPException as exc:
        status_code = exc.status_code
        raise
    except RateLimitExceeded:
        status_code = status.HTTP_429_TOO_MANY_REQUESTS
        raise
    except Exception:
        status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
        raise
    finally:
        latency_ms = int((perf_counter() - start) * 1000)
        if 400 <= status_code < 500 and not getattr(request.state, "error_code", None):
            request.state.error_code = f"http_{status_code}"
        if response is not None:
            response.headers["X-Request-ID"] = request.state.request_id
        log_structured_event(
            "api_request_completed",
            **build_request_log_context(
                request,
                status=status_code,
                latency_ms=latency_ms,
            ),
        )


@app.middleware("http")
async def clear_org_scope_middleware(request: Request, call_next):
    """Bound the multi-tenant org-scope to the request lifecycle.

    ``get_current_session`` stamps the authenticated org onto the request's DB
    session so the org-scoping backstop (app/db/org_scope.py) is active inside
    handlers. In production each request gets a fresh session discarded at
    request end, but the test harness shares one session across the request and
    its direct assertions — so we explicitly clear the stamp here, ensuring the
    scope can never leak past the request that set it.
    """
    from app.db.org_scope import clear_org_scope

    try:
        return await call_next(request)
    finally:
        db = getattr(request.state, "request_db", None)
        if db is not None:
            clear_org_scope(db)


if telemetry.enabled:
    app.add_middleware(HealthTelemetryMiddleware)


# ============================================================================
# Routers
# ============================================================================

# Auth router (always mounted)
app.include_router(auth.router)

# OIDC discovery for Workload Identity Federation
app.include_router(oidc.router)

# Public endpoints (no auth required - for frontend middleware)
app.include_router(public.router)

# NOTE: Import routers MUST be registered BEFORE surrogates router
# to avoid /{surrogate_id} matching "/import" path segments
app.include_router(surrogates_import.router)  # /surrogates/import prefix
app.include_router(import_templates.router)
app.include_router(custom_fields.router)

# Surrogates module routers
app.include_router(surrogates.router)
app.include_router(notes.router)  # Mixed paths: /surrogates/{id}/notes and /notes/{id}
app.include_router(
    interviews.router
)  # Mixed paths: /surrogates/{id}/interviews and /interviews/{id}
app.include_router(tasks.router)
app.include_router(surrogates_read.export_router)  # Token-auth surrogate export view

# Surrogate Journey (timeline view)
app.include_router(journey.router)  # Authenticated journey endpoints
app.include_router(journey.export_router)  # Token-auth export view

# Intended Parents module
app.include_router(intended_parents.router)

# Donors module
app.include_router(donors.router)

# Notifications (user-scoped)
app.include_router(notifications.router)

# Email and jobs routers
app.include_router(email_operations.router)
app.include_router(email_template_draft_tests.router)
app.include_router(email_template_drafts.router)
app.include_router(email_templates.router)
app.include_router(unsubscribe.router)
app.include_router(jobs.router)

# Webhooks (Meta Lead Ads webhook handler)
app.include_router(webhooks.router)

# Internal endpoints (scheduled/cron jobs - protected by INTERNAL_SECRET)
app.include_router(internal.router)
app.include_router(mailboxes.internal_router)
app.include_router(monitoring.router)

# Analytics endpoints (admin dashboards)
app.include_router(analytics.router)

# Ops endpoints (integration health, alerts)
app.include_router(ops.router)

# Platform admin endpoints (ops console - cross-org)
app.include_router(platform.router)
app.include_router(ops_cli_auth.router)
app.include_router(ops_cli_templates.router)

# AI Assistant endpoints
app.include_router(ai.router)

# Dashboard widgets
app.include_router(dashboard.router)

# User Integrations (Gmail, Zoom OAuth)
app.include_router(integrations.router)
app.include_router(calendar_bindings.router)
app.include_router(meta_crm_dataset.router)
app.include_router(mailboxes.router)
app.include_router(tickets.router)

# Meta OAuth Integration (Facebook Login for Business)
app.include_router(meta_oauth.router)
# Meta Lead Form Mapping
app.include_router(meta_forms.router)

# Audit Trail (Manager+)
app.include_router(audit.router)

# Compliance (Retention, Legal Holds)
app.include_router(compliance.router)

# Pipeline Configuration (Developer only)
app.include_router(pipelines.router)

# Permission Management (Manager+)
app.include_router(permissions.router)
app.include_router(record_scopes.router)

# Matches (Surrogate ↔ Intended Parent pairing)
app.include_router(matches.router)
app.include_router(match_work.router)

# Automation Workflows (Manager+)
app.include_router(workflows.router)  # Router already has prefix="/workflows"

# Campaigns (Bulk email sends - Manager+)
app.include_router(campaigns.router)

# Workflow Templates (Marketplace - Manager+)
app.include_router(templates.router)

# Application Forms
app.include_router(forms.router)
app.include_router(forms_public.router)

# Profile Card (case_manager+ only)
app.include_router(profile.router)

app.include_router(admin_meta.router)  # Already has prefix in router definition
app.include_router(admin_meta.ad_account_router)  # Meta ad account management
app.include_router(admin_meta.sync_router)  # Meta sync triggers

# Admin Versions (Developer-only)
app.include_router(admin_versions.router)

# Admin Exports (Developer-only)
app.include_router(admin_exports.router)

# Admin Imports (Developer-only)
app.include_router(admin_imports.router)

# Metadata API (Picklists - any authenticated user)
app.include_router(metadata.router)

# WebSocket for real-time notifications
app.include_router(ws_router.router)

# Queue Management (Surrogate Routing)
app.include_router(queues.router)

# File Attachments
app.include_router(attachments.router)

# Team Invitations
app.include_router(invites.router)

# Settings (organization and user preferences)
app.include_router(settings_router.router)

# Resend Email Configuration (Admin)
app.include_router(resend.router)

# Twilio Messaging Configuration (Admin)
app.include_router(twilio.router)

# Organization-scoped Messaging Consent Administration (Admin)
app.include_router(messaging.router)
app.include_router(messaging.media_router)
app.include_router(messaging_inbox.router)
app.include_router(messaging_public.router)

# Zapier Webhook Configuration (Admin)
app.include_router(zapier.router)

# Appointments (internal, authenticated)
app.include_router(appointments.router)
app.include_router(record_correspondence.router)

# Public Booking (unauthenticated)
app.include_router(booking.router)

# Email Tracking (public endpoints for pixel/click tracking)
app.include_router(tracking.router)

# Workflow metrics tracking (authenticated UI instrumentation events)
app.include_router(workflow_metrics.router)

# MFA (Multi-Factor Authentication)
app.include_router(mfa.router)

# Global Search
app.include_router(search.router)

# Status Change Requests (Admin approval workflow)
app.include_router(status_change_requests.router)

# Dev router (ONLY mounted in dev-like environments)
if settings.is_dev:
    app.include_router(dev.router)


# ============================================================================
# Health Checks
# ============================================================================

logger = logging.getLogger(__name__)


@app.get("/")
@limiter.exempt
def root() -> object:
    """Basic availability endpoint (scanner-friendly)."""
    return JSONResponse(
        content={"status": "ok"},
        headers={"Cache-Control": "public, max-age=3600", "Pragma": "public"},
    )


@app.get("/sitemap.xml")
@limiter.exempt
def sitemap() -> object:
    """Minimal sitemap to keep scanners happy."""
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        "  <url><loc>/</loc></url>\n"
        "</urlset>\n"
    )
    return Response(
        content=xml,
        media_type="application/xml",
        headers={"Cache-Control": "public, max-age=3600", "Pragma": "public"},
    )


def _check_db_connection() -> None:
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception as exc:
        logger.warning("Readiness DB check failed: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database unavailable",
        ) from exc


def _check_db_migrations() -> db_migrations.MigrationStatus | None:
    if not settings.DB_MIGRATION_CHECK:
        return None
    try:
        migration_status = db_migrations.get_migration_status(engine)
    except Exception as exc:
        logger.warning("Readiness migration check failed: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database migration check failed",
        ) from exc
    if not migration_status.is_up_to_date:
        logger.error(
            "Database migrations pending: current=%s head=%s",
            migration_status.current_heads,
            migration_status.head_revisions,
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database migrations pending",
        )
    return migration_status


def _check_redis_connection() -> dict:
    redis_url = get_redis_url()
    if not redis_url:
        if settings.REDIS_REQUIRED and not settings.RATE_LIMIT_FAIL_OPEN:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Redis required but not configured",
            )
        return {"status": "disabled", "required": settings.REDIS_REQUIRED}
    try:
        client = get_sync_redis_client()
        if client is None:
            if settings.REDIS_REQUIRED and not settings.RATE_LIMIT_FAIL_OPEN:
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="Redis required but unavailable",
                )
            return {"status": "degraded", "required": settings.REDIS_REQUIRED}
        client.ping()
        return {"status": "ok", "required": settings.REDIS_REQUIRED}
    except Exception as exc:
        logger.warning("Readiness Redis check failed: %s", exc)
        if settings.REDIS_REQUIRED or not settings.RATE_LIMIT_FAIL_OPEN:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Redis unavailable",
            ) from exc
        return {"status": "degraded", "required": settings.REDIS_REQUIRED}


@app.get("/healthz")
@limiter.exempt
async def healthz() -> object:
    """Liveness probe (no external dependencies)."""
    return {"status": "ok"}


@app.get("/readyz")
@limiter.exempt
def readyz() -> object:
    """Readiness probe (checks database connectivity)."""
    _check_db_connection()
    migration_status = _check_db_migrations()
    redis_status = _check_redis_connection()
    response = {"status": "ok", "env": settings.ENV, "version": settings.VERSION}
    if settings.DB_MIGRATION_CHECK:
        response["db_migrations"] = {
            "status": "ok",
            "current_heads": list(migration_status.current_heads) if migration_status else [],
            "head_revisions": list(migration_status.head_revisions) if migration_status else [],
        }
    else:
        response["db_migrations"] = {"status": "skipped"}
    response["redis"] = redis_status
    response["redis"]["fail_open"] = settings.RATE_LIMIT_FAIL_OPEN
    response["redis"]["configured"] = bool(get_redis_url())
    return response


@app.get("/health/live")
@limiter.exempt
async def health_live() -> object:
    """Liveness alias."""
    return await healthz()


@app.get("/health/ready")
@limiter.exempt
def health_ready() -> object:
    """Readiness alias."""
    return readyz()


@app.get("/health")
@limiter.exempt
def health() -> object:
    """Legacy health endpoint (alias to readiness check)."""
    return readyz()
