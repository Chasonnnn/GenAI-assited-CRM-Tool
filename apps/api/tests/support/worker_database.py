"""Give each pytest-xdist worker its own copy of the migrated test database."""

import os
import sys
from functools import partial

import psycopg
import pytest
from psycopg import sql
from sqlalchemy.engine import URL, make_url


def _execute(url: URL, statement: str, *names: str) -> None:
    admin = url.set(drivername="postgresql", database="postgres")
    with psycopg.connect(admin.render_as_string(hide_password=False), autocommit=True) as db:
        db.execute(sql.SQL(statement).format(*map(sql.Identifier, names)))


def create_worker_database(node) -> None:
    """Keep ownership on the controller so cleanup survives a worker crash."""
    url = make_url(os.environ["DATABASE_URL"])
    if not url.database or url.database == "crm":
        raise pytest.UsageError(
            "Parallel tests require a disposable DATABASE_URL. Run apps/api/run_tests.sh."
        )
    suffix = f"_{node.workerinput['testrunuid'][:8]}_{node.workerinput['workerid']}"
    available = 63 - len(suffix.encode())
    if available < 0:
        raise pytest.UsageError("Worker suffix exceeds PostgreSQL's 63-byte identifier limit")
    prefix = url.database.encode()[:available].decode(errors="ignore")
    name = prefix + suffix
    _execute(url, "CREATE DATABASE {} TEMPLATE {}", name, url.database)
    node.config.add_cleanup(partial(drop_worker_database, url.set(database=name)))
    node.workerinput["worker_database"] = name


def use_worker_database(config) -> None:
    if hasattr(config, "workerinput"):
        url = make_url(os.environ["DATABASE_URL"])
        copy = url.set(database=config.workerinput["worker_database"])
        os.environ["DATABASE_URL"] = copy.render_as_string(hide_password=False)


def drop_worker_database(url: URL) -> None:
    try:
        _execute(url, "DROP DATABASE IF EXISTS {} WITH (FORCE)", url.database)
    except psycopg.Error as error:
        # Report the failure without exposing connection details.
        print(f"Could not drop {url.database}: {type(error).__name__}", file=sys.stderr)
