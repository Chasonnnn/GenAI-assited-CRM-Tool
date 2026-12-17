import io
import logging
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

import httpx
import httpx2
import pytest
from google.cloud.error_reporting.util import HTTPContext


def test_report_exception_uses_sdk_http_context(monkeypatch):
    from app.core import gcp_monitoring

    reported: list[tuple[HTTPContext | None, str | None]] = []

    class StrictErrorReporter:
        def report_exception(
            self,
            http_context: HTTPContext | None = None,
            user: str | None = None,
        ) -> None:
            if http_context is not None and not isinstance(http_context, HTTPContext):
                raise TypeError("http_context must be an HTTPContext")
            reported.append((http_context, user))

    request = SimpleNamespace(
        method="POST",
        url=SimpleNamespace(path="/webhooks/resend/platform"),
        headers={
            "user-agent": "Svix-Webhooks/test",
            "x-request-id": "request-123",
        },
        state=SimpleNamespace(
            user_session=SimpleNamespace(
                user_id=uuid4(),
                org_id=uuid4(),
                role=SimpleNamespace(value="admin"),
            )
        ),
    )
    monkeypatch.setattr(gcp_monitoring, "_should_sample", lambda: True)

    gcp_monitoring.report_exception(StrictErrorReporter(), request)

    assert len(reported) == 1
    http_context, user = reported[0]
    assert isinstance(http_context, HTTPContext)
    assert vars(http_context) == {
        "method": "POST",
        "url": "/webhooks/resend/platform",
        "userAgent": "Svix-Webhooks/test",
        "referrer": None,
        "responseStatusCode": None,
        "remoteIp": None,
    }
    assert user is not None and "request_id=request-123" in user


def test_report_exception_serializes_through_the_real_sdk(monkeypatch):
    from google.auth.credentials import AnonymousCredentials
    from google.cloud.error_reporting import Client
    from google.cloud.error_reporting._gapic import _ErrorReportingGapicApi

    from app.core import gcp_monitoring
    from app.core.protobuf_guard import apply_protobuf_json_depth_guard

    apply_protobuf_json_depth_guard()
    rpc = Mock()
    reporter = Client(
        project="test-project", credentials=AnonymousCredentials(), service="test-api"
    )
    reporter._report_errors_api = _ErrorReportingGapicApi(rpc, "test-project")
    request = SimpleNamespace(
        method="GET",
        url=SimpleNamespace(path="/health/ready"),
        headers={},
        state=SimpleNamespace(),
    )
    monkeypatch.setattr(gcp_monitoring, "_should_sample", lambda: True)

    try:
        raise RuntimeError("Synthetic reporting regression")
    except RuntimeError:
        gcp_monitoring.report_exception(reporter, request)

    rpc.report_error_event.assert_called_once()
    event = rpc.report_error_event.call_args.kwargs["event"]
    assert "Synthetic reporting regression" in event.message
    assert event.service_context.service == "test-api"
    assert event.context.http_request.method == "GET"
    assert event.context.http_request.url == "/health/ready"


TWILIO_ACCOUNT_SID = "AC" + "7" * 32


def _send_twilio_message_over_local_adapter() -> None:
    """Send through the client the app builds; a local adapter answers for Twilio."""
    import json

    import requests
    from requests.adapters import BaseAdapter

    from app.services import twilio_transport

    class LocalTwilio(BaseAdapter):
        def send(self, request, **kwargs):
            response = requests.Response()
            response.status_code = 201
            response._content = json.dumps(
                {"sid": "SM" + "a" * 32, "account_sid": TWILIO_ACCOUNT_SID, "status": "queued"}
            ).encode()
            response.headers["content-type"] = "application/json"
            response.url = request.url
            response.request = request
            return response

        def close(self):
            pass

    client = twilio_transport.build_client(
        twilio_transport.TwilioCredentials(TWILIO_ACCOUNT_SID, "SK" + "8" * 32, "api-secret")
    )
    client.http_client.session.mount("https://", LocalTwilio())
    client.messages.create(to="+15555550142", from_="+15555550143", body="private body")


@pytest.mark.parametrize("monitoring", ["cloud_logging", "worker_fallback"])
def test_http_client_request_urls_stay_out_of_production_logs(monkeypatch, monitoring):
    """A query-string credential never reaches a log record at INFO or above."""
    import google.cloud.error_reporting as error_reporting
    import google.cloud.logging as cloud_logging
    from google.cloud.logging_v2.handlers import handlers as cloud_handlers

    from app.core import gcp_monitoring

    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(logging.Formatter("%(levelname)s %(name)s %(message)s"))
    root = logging.getLogger()
    saved_root = (root.level, list(root.handlers))
    url_loggers = ("httpx", "httpx2", "twilio.http_client")
    saved_levels = {name: logging.getLogger(name).level for name in url_loggers}

    class CloudClient:
        def __init__(self, project=None):
            pass

        def setup_logging(self, log_level=logging.INFO):
            # The real library function, with the handler Cloud Logging would attach.
            cloud_handlers.setup_logging(handler, log_level=log_level)

    monkeypatch.setattr(
        gcp_monitoring, "_monitoring_enabled", lambda: monitoring == "cloud_logging"
    )
    monkeypatch.setattr(cloud_logging, "Client", CloudClient)
    monkeypatch.setattr(cloud_handlers, "detect_resource", lambda: SimpleNamespace(type="global"))
    monkeypatch.setattr(error_reporting, "Client", Mock())
    for name in url_loggers:
        logging.getLogger(name).setLevel(logging.NOTSET)
    try:
        root.handlers = []
        clients = gcp_monitoring.setup_gcp_monitoring("api")
        if monitoring == "worker_fallback":
            # app/worker.py configures this when Cloud Logging is off.
            assert not clients.logging_enabled
            logging.basicConfig(level=logging.INFO, handlers=[handler])
        else:
            assert clients.logging_enabled

        for module in (httpx, httpx2):
            transport = module.MockTransport(lambda request, module=module: module.Response(200))
            with module.Client(transport=transport) as client:
                client.get("https://graph.example.test/me", params={"access_token": "app|secret"})
        _send_twilio_message_over_local_adapter()
        logging.getLogger("app.test").info("info logging is on")
    finally:
        root.setLevel(saved_root[0])
        root.handlers = saved_root[1]
        for name, level in saved_levels.items():
            logging.getLogger(name).setLevel(level)

    output = stream.getvalue()
    assert "INFO app.test info logging is on" in output
    assert "access_token" not in output
    assert "graph.example.test" not in output
    for twilio_text in (TWILIO_ACCOUNT_SID, "api.twilio.com", "BEGIN Twilio API Request"):
        assert twilio_text not in output
