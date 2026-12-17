"""Log-safe summaries of exceptions from HTTP clients and provider SDKs.

The text of an HTTP client or provider exception can hold a request URL with
its query string (Meta sends the app secret and user tokens as query
parameters), a credential fragment, or the provider's response body verbatim.
Log sites that handle such exceptions log ``exception_summary(exc)`` instead
of the exception text or its traceback.
"""

from __future__ import annotations

import logging
import re
import traceback
from collections.abc import Iterator

_SAFE_CODE_RE = re.compile(r"[A-Za-z0-9_.-]{1,64}")


def _attr(obj: object, name: str) -> object:
    # Some client exceptions raise from property access (httpx.RequestError.request).
    try:
        return getattr(obj, name, None)
    except Exception:
        return None


def _http_status(value: object) -> int | None:
    if isinstance(value, int) and not isinstance(value, bool) and 100 <= value <= 599:
        return value
    return None


def _safe_code(value: object) -> str | None:
    if isinstance(value, bool) or value is None:
        return None
    text = str(value) if isinstance(value, int) else value
    if isinstance(text, str) and _SAFE_CODE_RE.fullmatch(text):
        return text
    return None


def _status_and_code(exc: BaseException) -> tuple[int | None, str | None]:
    response = _attr(exc, "response")
    status = (
        _http_status(_attr(exc, "status_code"))  # openai, googleapiclient
        or _http_status(_attr(exc, "http_status"))
        or _http_status(_attr(exc, "status"))  # aiohttp, twilio
        or _http_status(_attr(response, "status_code"))  # httpx, requests
        or _http_status(_attr(response, "status"))
    )
    code_value = _attr(exc, "code")
    candidates: list[object] = []
    if _http_status(code_value) is not None and status is None:
        status = _http_status(code_value)  # google-genai: code is the HTTP status
    elif code_value is not None and code_value != status:
        candidates.append(code_value)  # openai error code, twilio error code
    status_value = _attr(exc, "status")
    if isinstance(status_value, str):
        candidates.append(status_value)  # google-genai: INVALID_ARGUMENT
    if isinstance(response, dict):  # botocore ClientError
        error = response.get("Error")
        metadata = response.get("ResponseMetadata")
        if isinstance(error, dict):
            candidates.append(error.get("Code"))
        if status is None and isinstance(metadata, dict):
            status = _http_status(metadata.get("HTTPStatusCode"))
    for candidate in candidates:
        code = _safe_code(candidate)
        if code is not None:
            return status, code
    return status, None


def _app_frame(exc: BaseException) -> str | None:
    location = None
    for frame, lineno in traceback.walk_tb(exc.__traceback__):
        module = frame.f_globals.get("__name__")
        if isinstance(module, str) and module.startswith("app."):
            location = f"{module}:{lineno}"
    return location


def _exception_chain(exc: BaseException) -> Iterator[BaseException]:
    seen: set[int] = set()
    current: BaseException | None = exc
    pending: list[BaseException] = []
    while current is not None and id(current) not in seen:
        seen.add(id(current))
        yield current
        for linked in (current.__cause__, current.__context__):
            if linked is not None:
                pending.append(linked)
        current = pending.pop(0) if pending else None


def exception_summary(exc: BaseException) -> str:
    """Return the class, HTTP status, provider error code and app frame of ``exc``.

    The summary never includes the exception text, its arguments, a URL, a
    response body, or a chained exception, so it is safe for any log sink.
    """
    status, code = _status_and_code(exc)
    parts = [type(exc).__name__]
    if status is not None:
        parts.append(f"status={status}")
    if code is not None:
        parts.append(f"code={code}")
    location = _app_frame(exc)
    if location is not None:
        parts.append(f"at={location}")
    return " ".join(parts)


def _client_exception_types() -> tuple[type[BaseException], ...]:
    import importlib

    types: list[type[BaseException]] = []
    candidates = (
        ("httpx", "HTTPError"),
        ("httpx", "InvalidURL"),
        ("httpx2", "HTTPError"),
        ("httpx2", "InvalidURL"),
        ("aiohttp", "ClientError"),
        ("requests", "RequestException"),
        ("openai", "OpenAIError"),
        ("google.genai.errors", "APIError"),
        ("google.api_core.exceptions", "GoogleAPIError"),
        ("google.auth.exceptions", "GoogleAuthError"),
        ("googleapiclient.errors", "Error"),
        ("twilio.base.exceptions", "TwilioException"),
        ("botocore.exceptions", "BotoCoreError"),
        ("botocore.exceptions", "ClientError"),
    )
    for module_name, attribute in candidates:
        try:
            value = getattr(importlib.import_module(module_name), attribute)
        except Exception:
            continue
        if isinstance(value, type) and issubclass(value, BaseException):
            types.append(value)
    return tuple(types)


_CLIENT_TYPES: tuple[type[BaseException], ...] | None = None


def is_client_exception(exc: BaseException) -> bool:
    """True when ``exc`` or an exception in its chain comes from an HTTP client or provider SDK."""
    global _CLIENT_TYPES
    if _CLIENT_TYPES is None:
        _CLIENT_TYPES = _client_exception_types()
    return any(isinstance(item, _CLIENT_TYPES) for item in _exception_chain(exc))


def safe_traceback(exc: BaseException) -> str:
    """Return the stack frames of ``exc`` and the summary of each chained exception.

    Frames hold file names, line numbers and source lines only; no exception text.
    """
    frames = "".join(traceback.format_tb(exc.__traceback__))
    causes = [exception_summary(item) for item in _exception_chain(exc)][1:]
    text = f"Traceback (most recent call last):\n{frames}{type(exc).__name__}: {exception_summary(exc)}"
    if causes:
        text += "\nChained: " + "; ".join(causes)
    return text


_GUARD_INSTALLED = False


def install_client_exception_log_guard() -> None:
    """Strip HTTP client and provider exception text from every log record.

    A record whose exc_info holds such an exception (directly or in its chain)
    loses the exc_info; its message gets the safe traceback instead. This
    covers catch-all logs that the app does not own, such as uvicorn's
    "Exception in ASGI application" and the unhandled-exception middleware.
    Records for other exceptions keep their full traceback.
    """
    global _GUARD_INSTALLED
    if _GUARD_INSTALLED:
        return
    previous_factory = logging.getLogRecordFactory()

    def factory(*args: object, **kwargs: object) -> logging.LogRecord:
        record = previous_factory(*args, **kwargs)
        exc_info = record.exc_info
        exc = exc_info[1] if isinstance(exc_info, tuple) and len(exc_info) == 3 else None
        if isinstance(exc, BaseException) and is_client_exception(exc):
            detail = safe_traceback(exc)
            if record.args:
                detail = detail.replace("%", "%%")
            record.msg = f"{record.msg}\n{detail}"
            record.exc_info = None
            record.exc_text = None
        return record

    logging.setLogRecordFactory(factory)
    _GUARD_INSTALLED = True
