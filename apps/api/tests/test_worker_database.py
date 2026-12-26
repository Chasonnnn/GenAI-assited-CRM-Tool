import os
from contextlib import ExitStack
from types import SimpleNamespace
from unittest.mock import Mock

import psycopg
import pytest
from sqlalchemy.engine import make_url

from tests.support import worker_database


@pytest.fixture
def execute(monkeypatch):
    execute = Mock()
    monkeypatch.setattr(worker_database, "_execute", execute)
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://localhost/crm")
    return execute


def node(cleanup, worker="gw0"):
    return SimpleNamespace(
        config=SimpleNamespace(add_cleanup=cleanup.callback),
        workerinput={"workerid": worker, "testrunuid": "12345678abcdef"},
    )


def test_fallback_is_serial_only(execute):
    worker_database.use_worker_database(SimpleNamespace())
    assert make_url(os.environ["DATABASE_URL"]).database == "crm"
    with ExitStack() as cleanup, pytest.raises(pytest.UsageError, match="apps/api/run_tests.sh"):
        worker_database.create_worker_database(node(cleanup))
    execute.assert_not_called()


def test_controller_drops_only_successful_copies_without_worker_shutdown(execute, monkeypatch):
    template = "postgresql+psycopg://localhost/crm_test"
    monkeypatch.setenv("DATABASE_URL", template)
    with ExitStack() as cleanup:
        first = node(cleanup)
        worker_database.create_worker_database(first)
        assert os.environ["DATABASE_URL"] == template
        execute.side_effect = psycopg.errors.DuplicateDatabase()
        with pytest.raises(psycopg.errors.DuplicateDatabase):
            worker_database.create_worker_database(node(cleanup, "gw1"))
        execute.side_effect = None
        worker_database.use_worker_database(first)
        assert os.environ["DATABASE_URL"] == template + "_12345678_gw0"

    assert [call.args[1:] for call in execute.call_args_list] == [
        ("CREATE DATABASE {} TEMPLATE {}", "crm_test_12345678_gw0", "crm_test"),
        ("CREATE DATABASE {} TEMPLATE {}", "crm_test_12345678_gw1", "crm_test"),
        ("DROP DATABASE IF EXISTS {} WITH (FORCE)", "crm_test_12345678_gw0"),
    ]


def test_long_template_keeps_run_and_worker_suffix(execute, monkeypatch):
    template = "測" * 21
    monkeypatch.setenv("DATABASE_URL", f"postgresql+psycopg://localhost/{template}")
    with ExitStack() as cleanup:
        worker_database.create_worker_database(node(cleanup, "gw12"))
        name = execute.call_args.args[2]
        assert len(name.encode()) <= 63
        assert name.endswith("_12345678_gw12")
        assert execute.call_args.args[3] == template
