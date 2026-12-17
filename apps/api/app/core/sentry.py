"""Sentry error reporting behind a privacy boundary.

tests/test_sentry_privacy.py proves each rule below through the real SDK with a
capturing transport. Hooks apply them to events (`before_send`), breadcrumbs
(`before_breadcrumb`) and streamed spans (`before_send_span`):

- An inbound request URL carries the route template, not the raw path. This
  applies to event `request.url`, span `url.full` and `url.path`, and the
  transaction name. Public token routes (unsubscribe, tracking, messaging,
  booking) send `{token}`, not the token.
- In any other URL or path text (outbound span names, breadcrumb data, log
  messages, log extras), path segments that look like an identifier or a token
  become `{id}`.
- No URL query string leaves: not in request data, span attributes, breadcrumb
  data, or log-message breadcrumbs such as the httpx "HTTP Request:" line.
- Email addresses and IPv4 and IPv6 addresses are replaced in every string,
  including Redis command and key text.
- Sensitive request headers are dropped by name, including Referer.
- uvicorn access-log breadcrumbs (client address and raw path) are dropped.
- The SDK data-collection policy sends no cookies, request or response bodies,
  frame variables, database query parameters or generative AI content.

The opaque internal `user_id` and `org_id` UUIDs stay in log extras: they are
not personal data, and they are needed to triage an error.

A hook never raises. If it cannot scrub a field, it drops that field.
"""

from __future__ import annotations

import logging
import re
from typing import Any
from urllib.parse import urlsplit, urlunsplit

import sentry_sdk
from sentry_sdk.integrations.fastapi import FastApiIntegration
from sentry_sdk.integrations.logging import LoggingIntegration
from sentry_sdk.integrations.sqlalchemy import SqlalchemyIntegration
from sentry_sdk.integrations.starlette import StarletteIntegration

# sentry-sdk 2.x truncated strings at 100,000 characters; 3.x truncates nothing by default.
SENTRY_MAX_VALUE_LENGTH = 100_000
SENTRY_TRACES_SAMPLE_RATE = 0.1

_HEADER_DENY_TERMS = [
    "forwarded",
    "-ip",
    "remote-",
    "via",
    "-user",
    "cookie",
    "email",
    "phone",
    "referer",
]

# sentry-sdk 3 replaced send_default_pii with data_collection, whose defaults collect more.
SENTRY_DATA_COLLECTION = {
    "user_info": False,
    "cookies": {"mode": "off"},
    "http_headers": {"request": {"mode": "denylist", "terms": _HEADER_DENY_TERMS}},
    "http_bodies": [],
    "url_query_params": {"mode": "off"},
    "graphql": {"document": False, "variables": False},
    "gen_ai": {"inputs": False, "outputs": False},
    "mcp": {"inputs": False, "outputs": False},
    "database_query_data": False,
    "queues": False,
    "stack_frame_variables": False,
}


_FILTERED = "[Filtered]"
_DROP = object()
# Subtrees that hold code locations and SDK metadata, not request data.
_UNSCRUBBED_KEYS = frozenset({"stacktrace", "modules", "sdk", "debug_meta"})
_INBOUND_URL_ATTRIBUTES = frozenset({"url.full", "url.path", "http.target", "http.url"})
_QUERY_KEYS = frozenset({"url.query", "http.query", "query_string", "http.fragment"})
_HEADER_ATTRIBUTE_PREFIX = "http.request.header."

_URL_OR_PATH_RE = re.compile(
    r"(?<![A-Za-z0-9+.-])[A-Za-z][A-Za-z0-9+.-]*://[^\s'\"<>]*|(?<![\w.~%-])/[^\s'\"<>]*"
)
_TOKEN_SEGMENT_RE = re.compile(
    r"\d+"
    r"|[0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12}"
    r"|(?=[^/]*\d)[A-Za-z0-9._~%+=-]{16,}"
    r"|[A-Za-z0-9._~%+=-]{24,}"
)
_EMAIL_RE = re.compile(
    r"(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]+(?:@|%40)[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}"
)
_IPV4_RE = re.compile(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])")
# A single colon next to a non-hex character is a delimiter, as in "ratelimit:<ip>:login".
_IPV6_RE = re.compile(
    r"(?<![0-9A-Fa-f])(?<![0-9A-Fa-f]:)(?<!::)(?:"
    r"(?:[0-9A-Fa-f]{1,4}:){7}[0-9A-Fa-f]{1,4}"
    r"|(?:[0-9A-Fa-f]{1,4}(?::[0-9A-Fa-f]{1,4})*)?::(?:[0-9A-Fa-f]{1,4}(?::[0-9A-Fa-f]{1,4})*)?"
    r")(?![0-9A-Fa-f])(?!:[0-9A-Fa-f:])"
)
# Provider key text, whole or masked (OpenAI 401: "sk-proj-****abcd"), and bearer values.
_PROVIDER_KEY_RE = re.compile(
    r"(?<![A-Za-z0-9])(?:sk|rk|pk)-[A-Za-z0-9_*-]{2,}"
    r"|(?<![A-Za-z0-9])AIza[0-9A-Za-z_-]{8,}"
    r"|\*{3,}[A-Za-z0-9_-]{1,8}"
    r"|(?i:bearer)\s+[A-Za-z0-9._~+/=-]{8,}"
)


def _template_path(path: str) -> str:
    return "/".join(
        "{id}" if segment and _TOKEN_SEGMENT_RE.fullmatch(segment) else segment
        for segment in path.split("/")
    )


def _scrub_url(match: re.Match[str]) -> str:
    text = match.group(0)
    base, has_query, _ = text.partition("?")
    base = base.partition("#")[0]
    scheme, separator, rest = base.partition("://")
    if separator:
        host, slash, path = rest.partition("/")
        base = f"{scheme}://{host}{slash}{_template_path(path)}"
    else:
        base = _template_path(base)
    return f"{base}?{_FILTERED}" if has_query else base


def _scrub_ipv6(match: re.Match[str]) -> str:
    return match.group(0) if match.group(0) == "::" else "[ip]"


def _scrub_text(text: str) -> str:
    # The SDK truncates at this length anyway; the bound keeps scrubbing linear in time.
    text = text[:SENTRY_MAX_VALUE_LENGTH]
    text = _PROVIDER_KEY_RE.sub("[key]", text)
    text = _URL_OR_PATH_RE.sub(_scrub_url, text)
    text = _EMAIL_RE.sub("[email]", text)
    text = _IPV4_RE.sub("[ip]", text)
    return _IPV6_RE.sub(_scrub_ipv6, text)


def _scrub(value: Any) -> Any:
    if isinstance(value, str):
        return _scrub_text(value)
    if isinstance(value, dict):
        scrubbed = {}
        for key, item in value.items():
            item = _scrub_field(key, item)
            if item is not _DROP:
                scrubbed[key] = item
        return scrubbed
    if isinstance(value, (list, tuple)):
        return [item for item in (_scrub_field(None, item) for item in value) if item is not _DROP]
    return value


def _scrub_field(key: Any, value: Any) -> Any:
    if key in _UNSCRUBBED_KEYS:
        return value
    if key in _QUERY_KEYS:
        return _DROP if value else value
    try:
        return _scrub(value)
    except Exception:
        return _DROP


def _denied_header(name: str) -> bool:
    lowered = name.lower()
    return any(term in lowered for term in _HEADER_DENY_TERMS)


def _route_url(url: str, template: str | None) -> str:
    parts = urlsplit(url)
    path = template if template else _template_path(parts.path)
    return urlunsplit((parts.scheme, parts.netloc, path, "", ""))


def _scrub_request(event: dict[str, Any]) -> None:
    request = event.get("request")
    if not isinstance(request, dict):
        return
    for key in ("query_string", "cookies", "data", "env"):
        request.pop(key, None)
    headers = request.get("headers")
    if isinstance(headers, dict):
        request["headers"] = {
            name: value for name, value in headers.items() if not _denied_header(name)
        }
    url = request.get("url")
    if isinstance(url, str):
        route_sourced = (event.get("transaction_info") or {}).get("source") == "route"
        template = event.get("transaction") if route_sourced else None
        request["url"] = _route_url(url, template if isinstance(template, str) else None)


def before_send(event: dict[str, Any], hint: dict[str, Any]) -> dict[str, Any] | None:
    """Scrub an error or message event; on a failure, drop the field that failed."""
    try:
        _scrub_request(event)
    except Exception:
        event.pop("request", None)
    scrubbed = {}
    for key, value in event.items():
        if key == "request":
            scrubbed[key] = value
            continue
        value = _scrub_field(key, value)
        if value is not _DROP:
            scrubbed[key] = value
    return scrubbed


def before_breadcrumb(crumb: dict[str, Any], hint: dict[str, Any]) -> dict[str, Any] | None:
    """Scrub a breadcrumb; drop it when it cannot be scrubbed."""
    try:
        if crumb.get("category") == "uvicorn.access":
            return None
        scrubbed = _scrub(crumb)
        return scrubbed if isinstance(scrubbed, dict) else None
    except Exception:
        return None


def before_send_span(span: dict[str, Any], hint: dict[str, Any]) -> dict[str, Any]:
    """Scrub a streamed span. Spans cannot be dropped, so a failure clears its data."""
    try:
        attributes = span.get("attributes") or {}
        route = attributes.get("http.route")
        inbound = attributes.get("sentry.op") == "http.server"
        template = route if inbound and isinstance(route, str) else None
        scrubbed = {}
        for key, value in attributes.items():
            if key.startswith(_HEADER_ATTRIBUTE_PREFIX) and _denied_header(
                key[len(_HEADER_ATTRIBUTE_PREFIX) :]
            ):
                continue
            if inbound and key in _INBOUND_URL_ATTRIBUTES and isinstance(value, str):
                try:
                    value = (
                        _route_url(value, template)
                        if "://" in value
                        else (template or _template_path(value.partition("?")[0]))
                    )
                except Exception:
                    continue
            value = _scrub_field(key, value)
            if value is not _DROP:
                scrubbed[key] = value
        name = span.get("name")
        span["attributes"] = scrubbed
        span["name"] = _scrub_text(name) if isinstance(name, str) else name
    except Exception:
        span["attributes"] = {}
        span["name"] = _FILTERED
    return span


def sentry_options(dsn: str, environment: str) -> dict:
    return {
        "dsn": dsn,
        "environment": environment,
        "integrations": [
            StarletteIntegration(),
            FastApiIntegration(),
            SqlalchemyIntegration(),
            # 3.x no longer enables this by default; keep 2.x error events and breadcrumbs.
            LoggingIntegration(
                level=None, event_level=logging.ERROR, breadcrumb_level=logging.INFO
            ),
        ],
        "traces_sample_rate": SENTRY_TRACES_SAMPLE_RATE,
        "attach_stacktrace": False,
        "max_request_body_size": "never",
        "max_value_length": SENTRY_MAX_VALUE_LENGTH,
        "data_collection": SENTRY_DATA_COLLECTION,
        "before_send": before_send,
        "before_breadcrumb": before_breadcrumb,
        "before_send_span": before_send_span,
    }


def init_sentry(dsn: str, environment: str) -> None:
    sentry_sdk.init(**sentry_options(dsn, environment))
