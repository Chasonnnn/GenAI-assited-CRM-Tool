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
from collections.abc import Iterator, Mapping
from enum import StrEnum
from types import MappingProxyType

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


def safe_code(value: object) -> str | None:
    """Return value when it is a short provider code (letters, digits, _ . -), else None."""
    return _safe_code(value)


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


_MAX_CHAIN_ITEMS = 32


def _exception_chain(exc: BaseException) -> Iterator[BaseException]:
    """Yield exc and each distinct exception in its __cause__/__context__ graph.

    "raise X from e" inside "except e" sets both links to e, so a repeated item
    is skipped and the walk goes on. The walk stops after _MAX_CHAIN_ITEMS.
    """
    seen: set[int] = set()
    pending: list[BaseException] = [exc]
    while pending and len(seen) < _MAX_CHAIN_ITEMS:
        current = pending.pop(0)
        if id(current) in seen:
            continue
        seen.add(id(current))
        yield current
        for linked in (current.__cause__, current.__context__):
            if linked is not None and id(linked) not in seen:
                pending.append(linked)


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


# ---------------------------------------------------------------------------
# Text to store or return for provider failures
# ---------------------------------------------------------------------------


class ProviderErrorCategory(StrEnum):
    TIMEOUT = "timeout"
    RATE_LIMIT = "rate_limit"
    AUTHORIZATION = "authorization"
    UNAVAILABLE = "unavailable"
    INVALID_REQUEST = "invalid_request"
    UNKNOWN = "unknown"


PROVIDER_ERROR_SENTENCES: Mapping[ProviderErrorCategory, str] = MappingProxyType(
    {
        ProviderErrorCategory.TIMEOUT: "The provider did not respond in time.",
        ProviderErrorCategory.RATE_LIMIT: "The provider rate limit or quota was reached.",
        ProviderErrorCategory.AUTHORIZATION: "The provider rejected the key or the access.",
        ProviderErrorCategory.UNAVAILABLE: "The provider is not available now.",
        ProviderErrorCategory.INVALID_REQUEST: "The provider rejected the request.",
        ProviderErrorCategory.UNKNOWN: "The provider request failed.",
    }
)

_CODE_CATEGORIES = {
    "DEADLINE_EXCEEDED": ProviderErrorCategory.TIMEOUT,
    "RESOURCE_EXHAUSTED": ProviderErrorCategory.RATE_LIMIT,
    "RATE_LIMIT_EXCEEDED": ProviderErrorCategory.RATE_LIMIT,
    "INSUFFICIENT_QUOTA": ProviderErrorCategory.RATE_LIMIT,
    "THROTTLING": ProviderErrorCategory.RATE_LIMIT,
    "THROTTLINGEXCEPTION": ProviderErrorCategory.RATE_LIMIT,
    "SLOWDOWN": ProviderErrorCategory.RATE_LIMIT,
    "UNAUTHENTICATED": ProviderErrorCategory.AUTHORIZATION,
    "PERMISSION_DENIED": ProviderErrorCategory.AUTHORIZATION,
    "INVALID_API_KEY": ProviderErrorCategory.AUTHORIZATION,
    "ACCESSDENIED": ProviderErrorCategory.AUTHORIZATION,
    "INVALIDACCESSKEYID": ProviderErrorCategory.AUTHORIZATION,
    "SIGNATUREDOESNOTMATCH": ProviderErrorCategory.AUTHORIZATION,
    "EXPIREDTOKEN": ProviderErrorCategory.AUTHORIZATION,
    "INVALID_GRANT": ProviderErrorCategory.AUTHORIZATION,
    "UNAVAILABLE": ProviderErrorCategory.UNAVAILABLE,
    "INTERNAL": ProviderErrorCategory.UNAVAILABLE,
    "SERVICEUNAVAILABLE": ProviderErrorCategory.UNAVAILABLE,
    "RATELIMITEXCEEDED": ProviderErrorCategory.RATE_LIMIT,
    "USERRATELIMITEXCEEDED": ProviderErrorCategory.RATE_LIMIT,
    "DAILYLIMITEXCEEDED": ProviderErrorCategory.RATE_LIMIT,
    "QUOTAEXCEEDED": ProviderErrorCategory.RATE_LIMIT,
    "AUTHERROR": ProviderErrorCategory.AUTHORIZATION,
    "BACKENDERROR": ProviderErrorCategory.UNAVAILABLE,
    "INVALID_ARGUMENT": ProviderErrorCategory.INVALID_REQUEST,
    "FAILED_PRECONDITION": ProviderErrorCategory.INVALID_REQUEST,
    "NOT_FOUND": ProviderErrorCategory.INVALID_REQUEST,
}

# Class-name fragments, checked over each class in the exception's MRO, for
# exceptions without an HTTP status (timeouts and connection failures).
_NAME_CATEGORIES = (
    ("Timeout", ProviderErrorCategory.TIMEOUT),
    ("DeadlineExceeded", ProviderErrorCategory.TIMEOUT),
    ("RateLimit", ProviderErrorCategory.RATE_LIMIT),
    ("TooManyRequests", ProviderErrorCategory.RATE_LIMIT),
    ("Authentication", ProviderErrorCategory.AUTHORIZATION),
    ("PermissionDenied", ProviderErrorCategory.AUTHORIZATION),
    ("Unauthorized", ProviderErrorCategory.AUTHORIZATION),
    ("Forbidden", ProviderErrorCategory.AUTHORIZATION),
    ("RefreshError", ProviderErrorCategory.AUTHORIZATION),
    ("NoCredentials", ProviderErrorCategory.AUTHORIZATION),
    ("Connect", ProviderErrorCategory.UNAVAILABLE),
    ("NetworkError", ProviderErrorCategory.UNAVAILABLE),
    ("RemoteProtocolError", ProviderErrorCategory.UNAVAILABLE),
    ("ServiceUnavailable", ProviderErrorCategory.UNAVAILABLE),
    ("InternalServerError", ProviderErrorCategory.UNAVAILABLE),
)


def category_for_status(status: int | None, code: str | None = None) -> ProviderErrorCategory:
    """Return the category for an HTTP status and an optional provider error code."""
    by_code = _CODE_CATEGORIES.get(code.upper()) if code else None
    if by_code is not None:
        return by_code
    if status in (408, 504):
        return ProviderErrorCategory.TIMEOUT
    if status == 429:
        return ProviderErrorCategory.RATE_LIMIT
    if status in (401, 403):
        return ProviderErrorCategory.AUTHORIZATION
    if status is not None and status >= 500:
        return ProviderErrorCategory.UNAVAILABLE
    if status is not None and 400 <= status < 500:
        return ProviderErrorCategory.INVALID_REQUEST
    return ProviderErrorCategory.UNKNOWN


def _provider_exception(exc: BaseException) -> BaseException:
    # The first HTTP client or provider exception in the chain carries the status and code.
    if _CLIENT_TYPES is None:
        is_client_exception(exc)
    for item in _exception_chain(exc):
        if isinstance(item, _CLIENT_TYPES or ()):
            return item
    return exc


def provider_error_category(exc: BaseException) -> ProviderErrorCategory:
    """Return the category of a provider failure from its status, code and class."""
    source = _provider_exception(exc)
    status, code = _status_and_code(source)
    category = category_for_status(status, code)
    if category is not ProviderErrorCategory.UNKNOWN:
        return category
    for item in (source, exc):
        if isinstance(item, TimeoutError):
            return ProviderErrorCategory.TIMEOUT
        for cls in type(item).__mro__:
            for fragment, named in _NAME_CATEGORIES:
                if fragment in cls.__name__:
                    return named
    return ProviderErrorCategory.UNKNOWN


def safe_error_summary(exc: BaseException) -> str:
    """Return the class, HTTP status and provider error code, without the app frame.

    For stored and user-visible fields; uses the provider exception in the chain
    when there is one.
    """
    source = _provider_exception(exc)
    status, code = _status_and_code(source)
    parts = [type(source).__name__]
    if status is not None:
        parts.append(f"status={status}")
    if code is not None:
        parts.append(f"code={code}")
    return " ".join(parts)


def provider_error_message(exc: BaseException, *, summary: bool = True) -> str:
    """Return the fixed sentence for the failure's category, plus the safe summary."""
    sentence = PROVIDER_ERROR_SENTENCES[provider_error_category(exc)]
    return f"{sentence} ({safe_error_summary(exc)})" if summary else sentence


def provider_response_message(
    status: int | None,
    code: object = None,
    *,
    category: ProviderErrorCategory | None = None,
) -> str:
    """Return the fixed sentence for a provider HTTP response that reported an error.

    ``category`` overrides the category for providers whose error codes carry it.
    """
    safe_code = _safe_code(code)
    category = category or category_for_status(_http_status(status), safe_code)
    sentence = PROVIDER_ERROR_SENTENCES[category]
    details = [f"status={status}"] if _http_status(status) is not None else []
    if safe_code is not None:
        details.append(f"code={safe_code}")
    return f"{sentence} ({' '.join(details)})" if details else sentence


def safe_error_text(exc: BaseException, *, summary: bool = True) -> str:
    """Return the text to store or return for an exception from mixed sources.

    An HTTP client or provider exception, or an exception with one in its
    __cause__ or __context__ chain, gets its category sentence: an app wrapper
    can copy the provider text into its own message. Any other exception is
    app-authored and keeps its own text.
    """
    if is_client_exception(exc):
        return provider_error_message(exc, summary=summary)
    return str(exc)
