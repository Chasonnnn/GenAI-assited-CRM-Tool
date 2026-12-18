"""Guard: no log call formats an email address, a partial one, or an unkeyed hash of one.

Log an internal id where one exists. Otherwise pass the address through
structured_logging.hash_email_for_log, which returns a keyed token.
"""

from __future__ import annotations

import ast
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[1] / "app"
LOG_METHODS = {"debug", "info", "warning", "warn", "error", "exception", "critical", "log"}
STRUCTURED_LOG_FUNCTIONS = {"log_structured_event"}
KEYED_HASH = "hash_email_for_log"
FORBIDDEN_HELPERS = {"hash_email", "mask_email", "_mask_email"}


def _call_name(node: ast.Call) -> str:
    func = node.func
    if isinstance(func, ast.Attribute):
        return func.attr
    if isinstance(func, ast.Name):
        return func.id
    return ""


def _is_log_call(node: ast.Call) -> bool:
    func = node.func
    if isinstance(func, ast.Attribute) and func.attr in LOG_METHODS:
        return "log" in ast.unparse(func.value).lower()
    return _call_name(node) in STRUCTURED_LOG_FUNCTIONS


def _names_an_email(name: str) -> bool:
    lowered = name.lower()
    return lowered.endswith("email") or lowered.endswith("emails")


def _email_expressions(node: ast.AST) -> list[str]:
    """Return email-bearing sub-expressions that are not wrapped in the keyed hash."""
    if isinstance(node, ast.Call):
        name = _call_name(node)
        if name == KEYED_HASH:
            return []
        if name in FORBIDDEN_HELPERS:
            return [ast.unparse(node)]
    if isinstance(node, ast.Attribute) and _names_an_email(node.attr):
        return [ast.unparse(node)]
    if isinstance(node, ast.Name) and _names_an_email(node.id):
        return [ast.unparse(node)]
    found: list[str] = []
    for child in ast.iter_child_nodes(node):
        found.extend(_email_expressions(child))
    return found


def _log_call_offenders() -> list[str]:
    offenders: list[str] = []
    for path in sorted(APP_ROOT.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call) or not _is_log_call(node):
                continue
            arguments = list(node.args) + [keyword.value for keyword in node.keywords]
            for argument in arguments:
                for expression in _email_expressions(argument):
                    relative = path.relative_to(APP_ROOT.parent)
                    offenders.append(f"{relative}:{node.lineno}: {expression}")
    return offenders


def test_no_log_call_formats_an_email_address():
    assert _log_call_offenders() == []


def test_guard_flags_raw_partial_and_unkeyed_email_values():
    source = (
        "logger.info('a %s', user.email)\n"
        "logger.warning('b %s', audit_service.hash_email(email))\n"
        "logger.info('c %s', mask_email(recipient_email))\n"
        "logger.info('d', extra={'target_email': target.email})\n"
        "logger.info('e %s', hash_email_for_log(user.email))\n"
        "logger.info('f %s', email_log.id)\n"
    )
    flagged = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Call) and _is_log_call(node):
            for argument in list(node.args) + [keyword.value for keyword in node.keywords]:
                flagged.extend(_email_expressions(argument))

    assert flagged == [
        "user.email",
        "audit_service.hash_email(email)",
        "mask_email(recipient_email)",
        "target.email",
    ]


async def test_google_callback_rejection_logs_a_keyed_token_only(monkeypatch, caplog):
    import hashlib
    import logging
    from types import SimpleNamespace

    from app.core.structured_logging import hash_email_for_log
    from app.services import auth_callback_service

    email = "Niki.Torres@outside.example"

    async def exchange(_code):
        return {"id_token": "id-token"}

    def reject_domain(_email):
        raise ValueError("domain not allowed")

    monkeypatch.setattr(
        auth_callback_service,
        "parse_oauth_state_payload",
        lambda _cookie: {"nonce": "nonce", "return_to": "app"},
    )
    monkeypatch.setattr(auth_callback_service, "verify_oauth_state", lambda *_args: (True, None))
    monkeypatch.setattr(auth_callback_service, "exchange_code_for_tokens", exchange)
    monkeypatch.setattr(
        auth_callback_service,
        "verify_id_token",
        lambda *_args, **_kwargs: SimpleNamespace(email=email),
    )
    monkeypatch.setattr(auth_callback_service, "validate_email_domain", reject_domain)
    request = SimpleNamespace(cookies={"oauth_state": "cookie"}, headers={})

    with caplog.at_level(logging.WARNING, logger="app.services.auth_callback_service"):
        await auth_callback_service.handle_google_callback(
            request, None, code="code", state="state", error=None
        )

    message = next(
        record.getMessage()
        for record in caplog.records
        if record.getMessage().startswith("Google OAuth callback rejected")
    )
    assert message.endswith(f"selected_email_hash={hash_email_for_log(email)}")
    assert "nik" not in message.lower()
    assert "outside" not in message
    assert hashlib.sha256(email.lower().encode()).hexdigest()[:12] not in message
