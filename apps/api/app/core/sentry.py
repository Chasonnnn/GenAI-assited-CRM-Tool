"""Sentry error reporting behind a privacy boundary.

No user identity, cookies, query strings, request or response bodies, frame
variables, database query data or generative AI content leaves the process.
Sensitive request headers are filtered by name.
"""

from __future__ import annotations

import logging

import sentry_sdk
from sentry_sdk.integrations.fastapi import FastApiIntegration
from sentry_sdk.integrations.logging import LoggingIntegration
from sentry_sdk.integrations.sqlalchemy import SqlalchemyIntegration
from sentry_sdk.integrations.starlette import StarletteIntegration

# sentry-sdk 2.x truncated strings at 100,000 characters; 3.x truncates nothing by default.
SENTRY_MAX_VALUE_LENGTH = 100_000
SENTRY_TRACES_SAMPLE_RATE = 0.1

_HEADER_DENY_TERMS = ["forwarded", "-ip", "remote-", "via", "-user", "cookie", "email", "phone"]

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
    }


def init_sentry(dsn: str, environment: str) -> None:
    sentry_sdk.init(**sentry_options(dsn, environment))
