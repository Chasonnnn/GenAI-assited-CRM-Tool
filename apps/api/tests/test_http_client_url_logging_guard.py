"""Guard: after the API or worker logging setup, HTTP clients log no request URL at INFO.

httpx and Twilio's client log each request URL, query string included, at INFO.
Provider query strings have carried credentials, so a later logger
reconfiguration must not bring those lines back.
"""

from __future__ import annotations

import json
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

API_ROOT = Path(__file__).resolve().parents[1]
URL_MARKER = "url-marker-5f1c"

PROBE = textwrap.dedent(
    """
    import importlib
    import json
    import logging
    import sys

    entry = sys.argv[1]
    if entry != "none":
        importlib.import_module(entry)

    records = []

    class Capture(logging.Handler):
        def emit(self, record):
            records.append(
                {"logger": record.name, "level": record.levelno, "message": record.getMessage()}
            )

    # Production logging (Cloud Logging or the worker's basicConfig) runs the root at INFO.
    logging.getLogger().setLevel(logging.INFO)
    logging.getLogger().addHandler(Capture(level=logging.DEBUG))

    import httpx

    with httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(200))) as client:
        client.get("https://graph.facebook.com/v1/me?access_token=MARKER")

    import requests
    from twilio.http.http_client import TwilioHttpClient

    def send(prepared, **_kwargs):
        response = requests.models.Response()
        response.status_code = 200
        response._content = b"{}"
        response.url = prepared.url
        return response

    twilio_client = TwilioHttpClient()
    twilio_client.session.send = send
    twilio_client.request(
        "GET", "https://api.twilio.com/2010-04-01/Accounts/MARKER/Messages.json",
        params={"PageSize": 1},
    )

    print("PROBE_RESULT " + json.dumps(records))
    """
).replace("MARKER", URL_MARKER)


def _url_lines(entry: str) -> list[dict]:
    completed = subprocess.run(
        [sys.executable, "-c", PROBE, entry],
        cwd=API_ROOT,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    assert completed.returncode == 0, completed.stderr[-2000:]
    line = next(line for line in completed.stdout.splitlines() if line.startswith("PROBE_RESULT "))
    records = json.loads(line.removeprefix("PROBE_RESULT "))
    return [
        record
        for record in records
        if record["logger"].startswith(("httpx", "twilio"))
        and record["level"] < 30
        and URL_MARKER in record["message"]
    ]


def test_probe_sees_url_lines_without_the_logging_setup():
    lines = _url_lines("none")
    assert {record["logger"] for record in lines} == {"httpx", "twilio.http_client"}


@pytest.mark.parametrize("entry", ["app.main", "app.worker"])
def test_entry_point_logging_setup_keeps_request_urls_out_of_info_logs(entry):
    assert _url_lines(entry) == []
