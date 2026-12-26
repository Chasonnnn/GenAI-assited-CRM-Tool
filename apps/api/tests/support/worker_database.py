"""Give each pytest-xdist worker its own copy of the migrated test database."""

import os
import sys

import psycopg
from psycopg import sql
from sqlalchemy.engine import URL, make_url


def _execute(url: URL, statement: str, *names: str) -> None:
    admin = url.set(drivername="postgresql", database="postgres")
    with psycopg.connect(admin.render_as_string(hide_password=False), autocommit=True) as db:
        db.execute(sql.SQL(statement).format(*map(sql.Identifier, names)))


def create_worker_database() -> URL | None:
    """Copy DATABASE_URL's database for this worker and point DATABASE_URL at the copy.

    Workers that share a database see each other's commits, so a test that reads a whole
    table passes or fails with the timing of another worker. Returns the URL of the copy,
    or None outside xdist.
    """
    worker = os.environ.get("PYTEST_XDIST_WORKER")
    if not worker:
        return None
    url = make_url(os.environ["DATABASE_URL"])
    run_id = os.environ["PYTEST_XDIST_TESTRUNUID"][:8]
    copy = url.set(database=f"{url.database}_{run_id}_{worker}")
    _execute(url, "CREATE DATABASE {} TEMPLATE {}", copy.database, url.database)
    os.environ["DATABASE_URL"] = copy.render_as_string(hide_password=False)
    return copy


def drop_worker_database(url: URL) -> None:
    try:
        _execute(url, "DROP DATABASE IF EXISTS {} WITH (FORCE)", url.database)
    except psycopg.Error as error:
        # An exception here would stop pytest-cov from saving this worker's coverage.
        print(f"Could not drop {url.database}: {type(error).__name__}", file=sys.stderr)
