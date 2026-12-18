"""Guard async routes that take a sync SQLAlchemy Session.

FastAPI runs a `def` route in the threadpool and an `async def` route on the event
loop. A sync Session query inside an `async def` route blocks every request on the
process until it returns, including the liveness probe.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

ROUTE_DECORATORS = {"get", "post", "put", "patch", "delete", "options", "head", "api_route"}


STREAMING_ALLOWLIST = {
    "chat_stream",
    "generate_email_template_stream",
    "summarize_surrogate_stream",
    "draft_email_stream",
    "analyze_dashboard_stream",
    "summarize_interview_stream",
    "summarize_all_interviews_stream",
    "generate_workflow_stream",
    "parse_schedule_stream",
    "get_ai_mapping_suggestions_stream",
}


def _iter_router_files() -> list[Path]:
    root = Path(__file__).resolve().parents[1]
    return sorted((root / "app" / "routers").rglob("*.py"))


def _is_route_fn(node: ast.AST) -> bool:
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return False
    for decorator in node.decorator_list:
        target = decorator.func if isinstance(decorator, ast.Call) else decorator
        if isinstance(target, ast.Attribute) and target.attr in ROUTE_DECORATORS:
            return True
    return False


def _has_sync_session_param(node: ast.AsyncFunctionDef) -> bool:
    for arg in node.args.args + node.args.kwonlyargs:
        if arg.annotation is None:
            continue
        ann = ast.unparse(arg.annotation)
        if "Session" in ann:
            return True
    return False


def _await_count(node: ast.AsyncFunctionDef) -> int:
    return sum(isinstance(n, ast.Await) for n in ast.walk(node))


def test_async_routes_with_sync_session_must_await_or_be_allowlisted_streams() -> None:
    offenders: list[str] = []

    for path in _iter_router_files():
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in tree.body:
            if not isinstance(node, ast.AsyncFunctionDef):
                continue
            if not _is_route_fn(node):
                continue
            if not _has_sync_session_param(node):
                continue

            if _await_count(node) > 0:
                continue
            if node.name in STREAMING_ALLOWLIST:
                continue

            offenders.append(f"{path}:{node.lineno}:{node.name}")

    assert not offenders, "Found async sync-DB routes with no await:\n" + "\n".join(offenders)


_SYNC_SESSION = re.compile(r"\bSession\b")

_STREAM = "streams a response; stream bodies are covered by STREAMING_ALLOWLIST"
_ASYNC_PROVIDER = (
    "awaits async provider I/O in a service that also uses the Session; "
    "moving its DB work off the loop belongs in that service"
)
_WEBHOOK_SERVICE = (
    "the service webhook handler awaits the body, then runs sync DB work on the loop; "
    "it needs a run_in_threadpool split in app/services/webhooks"
)
_OFFLOADED = "awaits the request body only; DB work runs through run_in_threadpool"

# Every async route that takes a sync Session, with the reason it is not `def`.
# A new route that takes a Session should be `def`; add it here only with a reason.
ASYNC_SESSION_ROUTES: dict[str, str] = {
    "admin_meta.py:trigger_forms_sync": _ASYNC_PROVIDER,
    "admin_meta.py:trigger_hierarchy_sync": _ASYNC_PROVIDER,
    "admin_meta.py:trigger_spend_sync": _ASYNC_PROVIDER,
    "ai_chat.py:chat_stream": _STREAM,
    "ai_focus.py:analyze_dashboard": _ASYNC_PROVIDER,
    "ai_focus.py:analyze_dashboard_stream": _STREAM,
    "ai_focus.py:draft_email": _ASYNC_PROVIDER,
    "ai_focus.py:draft_email_stream": _STREAM,
    "ai_focus.py:generate_email_template_stream": _STREAM,
    "ai_focus.py:summarize_surrogate": _ASYNC_PROVIDER,
    "ai_focus.py:summarize_surrogate_stream": _STREAM,
    "ai_schedule.py:parse_schedule": _ASYNC_PROVIDER,
    "ai_schedule.py:parse_schedule_stream": _STREAM,
    "ai_studio.py:generate_studio_draft": _ASYNC_PROVIDER,
    "ai_workflows.py:generate_workflow_stream": _STREAM,
    "analytics.py:export_analytics_pdf": _ASYNC_PROVIDER,
    "auth.py:google_callback": _ASYNC_PROVIDER,
    "calendar_bindings.py:discover_google_calendars": _ASYNC_PROVIDER,
    "calendar_bindings.py:update_google_calendar_bindings": _ASYNC_PROVIDER,
    "email_template_draft_tests.py:send_email_template_draft_test": _ASYNC_PROVIDER,
    "email_templates.py:send_test_email": _ASYNC_PROVIDER,
    "integrations.py:create_zoom_meeting": _ASYNC_PROVIDER,
    "integrations.py:gcp_callback": _ASYNC_PROVIDER,
    "integrations.py:get_google_calendar_events": _ASYNC_PROVIDER,
    "integrations.py:gmail_callback": _ASYNC_PROVIDER,
    "integrations.py:google_calendar_callback": _ASYNC_PROVIDER,
    "integrations.py:sync_google_calendar_now": _ASYNC_PROVIDER,
    "integrations.py:zoom_callback": _ASYNC_PROVIDER,
    "interviews.py:request_transcription": _ASYNC_PROVIDER,
    "interviews.py:summarize_all_interviews": _ASYNC_PROVIDER,
    "interviews.py:summarize_all_interviews_stream": _STREAM,
    "interviews.py:summarize_interview": _ASYNC_PROVIDER,
    "interviews.py:summarize_interview_stream": _STREAM,
    "invites.py:create_invite": _ASYNC_PROVIDER,
    "invites.py:resend_invite": _ASYNC_PROVIDER,
    "mailboxes.py:complete_journal_oauth": _ASYNC_PROVIDER,
    "meta_forms.py:sync_meta_forms": _ASYNC_PROVIDER,
    "meta_oauth.py:connect_assets": _ASYNC_PROVIDER,
    "meta_oauth.py:list_available_assets": _ASYNC_PROVIDER,
    "meta_oauth.py:meta_callback": _ASYNC_PROVIDER,
    "platform.py:send_platform_system_email_campaign": _ASYNC_PROVIDER,
    "platform.py:send_test_org_system_email_template": _ASYNC_PROVIDER,
    "platform.py:send_test_platform_system_email_template": _ASYNC_PROVIDER,
    "platform.py:test_send_platform_email_template": _ASYNC_PROVIDER,
    "resend.py:test_api_key": _ASYNC_PROVIDER,
    "resend.py:update_settings": _ASYNC_PROVIDER,
    "surrogates_email.py:send_surrogate_email": _ASYNC_PROVIDER,
    "surrogates_import.py:get_ai_mapping_suggestions": _ASYNC_PROVIDER,
    "surrogates_import.py:get_ai_mapping_suggestions_stream": _STREAM,
    "surrogates_import.py:preview_csv_enhanced": _ASYNC_PROVIDER,
    "unsubscribe.py:unsubscribe_post": _OFFLOADED,
    "webhooks.py:google_gmail_push_webhook": _OFFLOADED,
    "webhooks.py:receive_meta_webhook": _WEBHOOK_SERVICE,
    "webhooks.py:resend_platform_webhook": _WEBHOOK_SERVICE,
    "webhooks.py:resend_webhook": _WEBHOOK_SERVICE,
    "webhooks.py:simulate_meta_webhook": _WEBHOOK_SERVICE,
    "webhooks.py:twilio_inbound_webhook": _WEBHOOK_SERVICE,
    "webhooks.py:twilio_status_webhook": _WEBHOOK_SERVICE,
    "webhooks.py:zapier_webhook": _OFFLOADED,
    "webhooks.py:zoom_webhook": _WEBHOOK_SERVICE,
}


def _takes_sync_session(node: ast.AsyncFunctionDef) -> bool:
    return any(
        arg.annotation is not None and _SYNC_SESSION.search(ast.unparse(arg.annotation))
        for arg in node.args.args + node.args.kwonlyargs
    )


def _async_session_routes() -> set[str]:
    found: set[str] = set()
    for path in _iter_router_files():
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in tree.body:
            if isinstance(node, ast.AsyncFunctionDef) and _is_route_fn(node):
                if _takes_sync_session(node):
                    found.add(f"{path.name}:{node.name}")
    return found


def test_async_routes_with_sync_session_are_listed_with_a_reason() -> None:
    found = _async_session_routes()

    unlisted = sorted(found - ASYNC_SESSION_ROUTES.keys())
    assert not unlisted, (
        "Async routes take a sync Session; make them `def` or offload the DB work "
        "and list them in ASYNC_SESSION_ROUTES with a reason:\n" + "\n".join(unlisted)
    )
    stale = sorted(ASYNC_SESSION_ROUTES.keys() - found)
    assert not stale, "ASYNC_SESSION_ROUTES lists routes that are gone or now `def`:\n" + "\n".join(
        stale
    )
