"""The API container command: one uvicorn process, no access log, and the app serves with it."""

from __future__ import annotations

import json
import os
import re
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx
from uvicorn.config import Config
from uvicorn.main import main as uvicorn_cli

API_ROOT = Path(__file__).resolve().parents[1]
STARTUP_TIMEOUT_SECONDS = 90


def _container_command() -> list[str]:
    dockerfile = (API_ROOT / "Dockerfile").read_text(encoding="utf-8")
    match = re.search(r"^CMD (.+)$", dockerfile, re.MULTILINE)
    assert match, "apps/api/Dockerfile has no exec-form CMD"
    return json.loads(match.group(1))


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def test_container_command_runs_one_process_without_access_log(monkeypatch) -> None:
    command = _container_command()
    assert command[0] == "uvicorn"

    params = uvicorn_cli.make_context("uvicorn", command[1:]).params
    assert params["app"] == "app.main:app"
    assert params["workers"] == 1
    assert params["access_log"] is False
    assert params["reload"] is False

    # An explicit --workers 1 wins over WEB_CONCURRENCY, so no env var can bring
    # back the multiprocess supervisor.
    monkeypatch.setenv("WEB_CONCURRENCY", "4")
    config = Config(app=params["app"], workers=params["workers"], access_log=False)
    assert config.workers == 1
    assert config.use_subprocess is False


def test_app_serves_requests_with_the_container_command(tmp_path) -> None:
    args = _container_command()[1:]
    port = _free_port()
    args[args.index("--host") + 1] = "127.0.0.1"
    args[args.index("--port") + 1] = str(port)
    log_path = tmp_path / "uvicorn.log"

    with log_path.open("w", encoding="utf-8") as log_file:
        process = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", *args],
            cwd=API_ROOT,
            env=dict(os.environ),
            stdout=log_file,
            stderr=subprocess.STDOUT,
        )
        try:
            deadline = time.monotonic() + STARTUP_TIMEOUT_SECONDS
            live_status = None
            while time.monotonic() < deadline and process.poll() is None:
                try:
                    live_status = httpx.get(
                        f"http://127.0.0.1:{port}/health/live", timeout=2
                    ).status_code
                except httpx.TransportError:
                    time.sleep(0.2)
                    continue
                break
            assert live_status == 200, log_path.read_text(encoding="utf-8")
            assert (
                httpx.get(f"http://127.0.0.1:{port}/healthz?probe=1", timeout=5).status_code == 200
            )
        finally:
            process.send_signal(signal.SIGTERM)
            try:
                exit_code = process.wait(timeout=30)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
                raise

    output = log_path.read_text(encoding="utf-8")
    # uvicorn re-raises the captured SIGTERM after a graceful shutdown.
    assert exit_code in (0, -signal.SIGTERM), output
    assert "Started server process" in output
    assert "Application shutdown complete" in output
    assert "Started parent process" not in output
    assert "Child process" not in output
    assert "GET /health/live" not in output
    assert "probe=1" not in output
