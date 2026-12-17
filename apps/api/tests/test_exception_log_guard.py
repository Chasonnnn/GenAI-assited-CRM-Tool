"""Ratchet: no new log call writes raw exception text or a traceback.

The text of an HTTP client or provider SDK exception can hold a URL with a
query string, a credential or a provider response body (see
app/core/safe_errors.py). A static check cannot tell where an exception comes
from, so this guard counts every raw-exception log call in app/ per file and
fails when a count grows. Log ``exception_summary(exc)`` instead, or
``type(exc).__name__`` for errors that never come from an external call.
"""

from __future__ import annotations

import ast
from collections import Counter
from pathlib import Path

APP_DIR = Path(__file__).resolve().parents[1] / "app"
LOG_METHODS = {"debug", "info", "warning", "error", "exception", "critical", "log"}
SAFE_WRAPPERS = {"type", "exception_summary"}
SAFE_ATTRIBUTES = {"status_code", "status", "code", "__class__", "__name__"}

# Raw-exception log calls that remain, per file. Each was reviewed in the
# Repair round 2 inventory: database, Redis, storage, local parsing or internal
# errors, or a traceback log whose client exception text the runtime guard
# (install_client_exception_log_guard) strips. Lower a count when you remove a
# site; never raise one.
BASELINE = {
    "core/deps.py": 1,
    "core/gcp_monitoring.py": 4,
    "core/migrations.py": 1,
    "core/rate_limit.py": 3,
    "core/websocket.py": 1,
    "jobs/handlers/imports.py": 1,
    "jobs/handlers/webhooks.py": 1,
    "jobs/handlers/workflows.py": 2,
    "jobs/handlers/zapier.py": 1,
    "jobs/scan_attachment.py": 13,
    "main.py": 6,
    "routers/ai_schedule.py": 1,
    "routers/ai_workflows.py": 1,
    "routers/auth.py": 2,
    "routers/integrations.py": 2,
    "routers/meta_oauth.py": 1,
    "routers/platform.py": 2,
    "routers/surrogates_email.py": 1,
    "services/ai_chat_service.py": 2,
    "services/ai_email_template_service.py": 1,
    "services/ai_interview_service.py": 1,
    "services/ai_response_validation.py": 4,
    "services/ai_task_service.py": 1,
    "services/ai_workflow_service.py": 1,
    "services/alert_service.py": 1,
    "services/appointment_integrations.py": 2,
    "services/attachment_service.py": 3,
    "services/auth_service.py": 4,
    "services/dashboard_service.py": 2,
    "services/form_submission_service.py": 1,
    "services/google_calendar_sync_service.py": 3,
    "services/google_tasks_sync_service.py": 5,
    "services/ip_service.py": 2,
    "services/meta_crm_dataset_monitor_service.py": 2,
    "services/meta_crm_dataset_service.py": 2,
    "services/meta_lead_service.py": 2,
    "services/meta_token_service.py": 3,
    "services/notification_service.py": 1,
    "services/oauth_service.py": 2,
    "services/platform_service.py": 1,
    "services/schedule_parser.py": 1,
    "services/search_service.py": 9,
    "services/session_service.py": 2,
    "services/surrogate_events.py": 2,
    "services/surrogate_service.py": 5,
    "services/surrogate_status_service.py": 1,
    "services/task_service.py": 1,
    "services/zapier_monitor_service.py": 2,
    "services/zapier_outbound_service.py": 1,
    "worker.py": 20,
}


def _is_logger_call(node: ast.Call) -> bool:
    func = node.func
    if not isinstance(func, ast.Attribute) or func.attr not in LOG_METHODS:
        return False
    target = func.value
    name = target.id if isinstance(target, ast.Name) else getattr(target, "attr", "")
    return name.lower().endswith("logger") or name in {"log", "logging"}


def _raw_use(node: ast.AST, names: set[str], parent: ast.AST | None = None) -> bool:
    if isinstance(node, ast.Name) and node.id in names:
        if isinstance(parent, ast.Call) and getattr(parent.func, "id", None) in SAFE_WRAPPERS:
            return False
        return not (isinstance(parent, ast.Attribute) and parent.attr in SAFE_ATTRIBUTES)
    if isinstance(node, ast.Attribute) and node.attr in SAFE_ATTRIBUTES:
        return False
    return any(_raw_use(child, names, node) for child in ast.iter_child_nodes(node))


def _raw_exception_log_lines(tree: ast.AST) -> list[int]:
    lines: list[int] = []

    def visit(node: ast.AST, handler_names: frozenset[str]) -> None:
        if isinstance(node, ast.ExceptHandler) and node.name:
            handler_names = handler_names | {node.name}
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            handler_names = frozenset()
        if isinstance(node, ast.Call) and _is_logger_call(node):
            exc_info = [k for k in node.keywords if k.arg == "exc_info"]
            traceback = node.func.attr == "exception" or any(
                not (isinstance(k.value, ast.Constant) and not k.value.value) for k in exc_info
            )
            arguments = [*node.args, *(k.value for k in node.keywords if k.arg != "exc_info")]
            if traceback or any(_raw_use(arg, set(handler_names)) for arg in arguments):
                lines.append(node.lineno)
        for child in ast.iter_child_nodes(node):
            visit(child, handler_names)

    visit(tree, frozenset())
    return lines


def _counts() -> dict[str, int]:
    counts: Counter[str] = Counter()
    for path in sorted(APP_DIR.rglob("*.py")):
        tree = ast.parse(path.read_text(), filename=str(path))
        found = _raw_exception_log_lines(tree)
        if found:
            counts[path.relative_to(APP_DIR).as_posix()] = len(found)
    return dict(counts)


def test_guard_detects_raw_exception_logs():
    source = """
try:
    pass
except Exception as exc:
    logger.error(f"failed: {exc}")
    logger.warning("failed: %s", exc)
    logger.warning("failed: %s", str(exc))
    logger.error("failed: %s", exc.response.text)
    logger.exception("failed")
    logger.warning("failed", exc_info=True)
    logger.warning("failed: %s", type(exc).__name__)
    logger.warning("failed: %s", exception_summary(exc))
    logger.warning("failed: %s", exc.response.status_code)
    logger.warning("failed", exc_info=False)
"""
    assert _raw_exception_log_lines(ast.parse(source)) == [5, 6, 7, 8, 9, 10]


def test_no_new_raw_exception_logs():
    counts = _counts()
    grown = {f: (n, BASELINE.get(f, 0)) for f, n in counts.items() if n > BASELINE.get(f, 0)}
    assert not grown, (
        "New log call writes raw exception text or a traceback (found, allowed). "
        f"Log exception_summary(exc) from app.core.safe_errors instead: {grown}"
    )
    stale = {f: (counts.get(f, 0), n) for f, n in BASELINE.items() if counts.get(f, 0) < n}
    assert not stale, f"Lower BASELINE to the current count (found, allowed): {stale}"
