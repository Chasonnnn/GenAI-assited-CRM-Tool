"""Guard async routes that take a sync SQLAlchemy Session.

FastAPI runs a `def` route in the threadpool and an `async def` route on the event
loop. A sync Session query inside an `async def` route blocks every request on the
process until it returns, including the liveness probe.
"""

from __future__ import annotations

import ast
import re
from collections.abc import Collection
from functools import cache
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


def _has_sync_session_param(node: ast.AsyncFunctionDef, aliases: frozenset[str]) -> bool:
    for arg in node.args.args + node.args.kwonlyargs:
        if arg.annotation is None:
            continue
        ann = ast.unparse(arg.annotation)
        if "Session" in ann:
            return True
    return _takes_sync_session(node, aliases)


def _await_count(node: ast.AsyncFunctionDef) -> int:
    return sum(isinstance(n, ast.Await) for n in ast.walk(node))


def test_async_routes_with_sync_session_must_await_or_be_allowlisted_streams() -> None:
    offenders: list[str] = []

    for path in _iter_router_files():
        tree = ast.parse(path.read_text(encoding="utf-8"))
        aliases = _session_aliases(tree, _module_name(path))
        for node in tree.body:
            if not isinstance(node, ast.AsyncFunctionDef):
                continue
            if not _is_route_fn(node):
                continue
            if not _has_sync_session_param(node, aliases):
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
_OFFLOADED = (
    "awaits only the request body, the form or threadpool calls; "
    "DB work runs through run_in_threadpool"
)
_SERVICE_OFFLOADED = (
    "awaits async provider I/O; the service runs its heavy sync work through "
    "run_in_threadpool, and only short sync queries (under about 100 ms) stay on the loop"
)
_KNOWN_LOOP_WORK = (
    "runs sync work of 100 ms or more on the event loop; "
    "the follow-up is named in the runtime lane report"
)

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
    "analytics.py:export_analytics_pdf": _SERVICE_OFFLOADED,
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
    "match_work.py:upload_file": _OFFLOADED,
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
    "surrogates_email.py:send_surrogate_email": _SERVICE_OFFLOADED,
    "surrogates_import.py:get_ai_mapping_suggestions": _ASYNC_PROVIDER,
    "surrogates_import.py:get_ai_mapping_suggestions_stream": _STREAM,
    "surrogates_import.py:preview_csv_enhanced": _KNOWN_LOOP_WORK,
    "unsubscribe.py:unsubscribe_post": _OFFLOADED,
    "webhooks.py:google_gmail_push_webhook": _OFFLOADED,
    "webhooks.py:receive_meta_webhook": _OFFLOADED,
    "webhooks.py:resend_platform_webhook": _OFFLOADED,
    "webhooks.py:resend_webhook": _OFFLOADED,
    "webhooks.py:simulate_meta_webhook": _OFFLOADED,
    "webhooks.py:twilio_inbound_webhook": _OFFLOADED,
    "webhooks.py:twilio_status_webhook": _OFFLOADED,
    "webhooks.py:zapier_webhook": _OFFLOADED,
    "webhooks.py:zoom_webhook": _OFFLOADED,
}


def _app_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _module_name(path: Path) -> str:
    return ".".join(path.relative_to(_app_root()).with_suffix("").parts)


def _is_get_db_dependency(node: ast.AST) -> bool:
    """Match `Depends(get_db)`: the request Session dependency, however it is typed."""
    if not isinstance(node, ast.Call) or not node.args:
        return False
    func, target = node.func, node.args[0]
    func_name = func.id if isinstance(func, ast.Name) else getattr(func, "attr", None)
    target_name = target.id if isinstance(target, ast.Name) else getattr(target, "attr", None)
    return func_name == "Depends" and target_name == "get_db"


def _mentions_sync_session(node: ast.AST, aliases: Collection[str]) -> bool:
    for child in ast.walk(node):
        if isinstance(child, ast.Name) and (child.id == "Session" or child.id in aliases):
            return True
        if isinstance(child, ast.Attribute) and child.attr == "Session":
            return True
        if isinstance(child, ast.Constant) and isinstance(child.value, str):
            if _SYNC_SESSION.search(child.value):
                return True
        if _is_get_db_dependency(child):
            return True
    return False


def _alias_target(node: ast.stmt) -> tuple[str, ast.expr] | None:
    if isinstance(node, ast.Assign) and len(node.targets) == 1:
        target = node.targets[0]
        if isinstance(target, ast.Name):
            return target.id, node.value
    if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.value:
        return node.target.id, node.value
    if isinstance(node, ast.TypeAlias):
        return node.name.id, node.value
    return None


@cache
def _module_session_aliases() -> dict[str, frozenset[str]]:
    """Module-level names in app/ that alias the sync Session, such as
    `DbDep = Annotated[Session, Depends(get_db)]`, including imported aliases."""
    trees = {
        _module_name(path): ast.parse(path.read_text(encoding="utf-8"))
        for path in sorted((_app_root() / "app").rglob("*.py"))
    }
    found: dict[str, set[str]] = {module: set() for module in trees}
    changed = True
    while changed:
        changed = False
        for module, tree in trees.items():
            aliases = found[module]
            for node in tree.body:
                if isinstance(node, ast.ImportFrom) and node.module in found:
                    for name in node.names:
                        local = name.asname or name.name
                        if name.name in found[node.module] and local not in aliases:
                            aliases.add(local)
                            changed = True
                    continue
                alias = _alias_target(node)
                if alias is None or alias[0] in aliases:
                    continue
                if _mentions_sync_session(alias[1], aliases):
                    aliases.add(alias[0])
                    changed = True
    return {module: frozenset(names) for module, names in found.items()}


def _session_aliases(_tree: ast.Module, module: str) -> frozenset[str]:
    return _module_session_aliases().get(module, frozenset())


def _takes_sync_session(node: ast.AsyncFunctionDef, aliases: frozenset[str]) -> bool:
    positional = node.args.posonlyargs + node.args.args
    defaults: list[ast.expr | None] = [None] * (len(positional) - len(node.args.defaults)) + list(
        node.args.defaults
    )
    params = list(zip(positional, defaults, strict=True)) + list(
        zip(node.args.kwonlyargs, node.args.kw_defaults, strict=True)
    )
    return any(
        (arg.annotation is not None and _mentions_sync_session(arg.annotation, aliases))
        or (default is not None and _is_get_db_dependency(default))
        for arg, default in params
    )


def _async_session_routes() -> set[str]:
    found: set[str] = set()
    for path in _iter_router_files():
        tree = ast.parse(path.read_text(encoding="utf-8"))
        aliases = _session_aliases(tree, _module_name(path))
        for node in tree.body:
            if isinstance(node, ast.AsyncFunctionDef) and _is_route_fn(node):
                if _takes_sync_session(node, aliases):
                    found.add(f"{path.name}:{node.name}")
    return found


def test_session_aliases_resolve_to_the_sync_session() -> None:
    aliases = _module_session_aliases()

    assert "DatabaseDep" in aliases["app.routers.match_work"]
    assert "DbDep" in aliases["app.routers.record_correspondence"]
    assert "Database" in aliases["app.routers.ops_cli_templates"]
    assert "DB" in aliases["app.routers.record_scopes"]
    # A user-session alias is not a database Session.
    assert "SessionDep" not in aliases["app.routers.match_work"]
    assert "Staff" not in aliases["app.routers.record_scopes"]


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
