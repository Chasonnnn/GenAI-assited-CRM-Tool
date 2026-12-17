"""The single-baby delivery columns drop without reviving deleted babies."""

import json
import uuid
from datetime import UTC, datetime
from pathlib import Path

import pytest
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.pool import NullPool

from alembic import command
from app.core.encryption import decrypt_value, encrypt_value

API_ROOT = Path(__file__).resolve().parents[1]
PREVIOUS = "20261216_2030_delivery_babies"
REVISION = "20261217_1000_drop_single_baby_columns"
FROZEN = datetime(2020, 1, 1, tzinfo=UTC)
LEGACY_COLUMNS = {"delivery_baby_gender", "delivery_baby_weight"}
TWINS = [
    {"name": "First", "gender": "Male", "weight": "8 lb", "length": "20 in"},
    {"name": "Second", "gender": "Female", "weight": "6 lb", "length": "18 in"},
]


def _alembic_config(connection) -> Config:
    config = Config()
    config.set_main_option("script_location", str(API_ROOT / "alembic"))
    config.attributes["connection"] = connection
    return config


def _seed(connection):
    org = connection.execute(
        text("INSERT INTO organizations (name, slug) VALUES ('Delivery', :slug) RETURNING id"),
        {"slug": uuid.uuid4().hex},
    ).scalar_one()
    pipeline = connection.execute(
        text(
            "INSERT INTO pipelines (organization_id, name, is_default, current_version) "
            "VALUES (:org, 'Delivery', false, 1) RETURNING id"
        ),
        {"org": org},
    ).scalar_one()
    stage = connection.execute(
        text(
            'INSERT INTO pipeline_stages (pipeline_id, stage_key, stage_type, label, color, "order", '
            "slug) VALUES (:pipeline, 'new', 'intake', 'New', '#000000', 1, 'new') RETURNING id"
        ),
        {"pipeline": pipeline},
    ).scalar_one()
    # (legacy gender, legacy weight, stored babies). A NULL delivery_babies beside a
    # legacy value means a user removed every baby after 20261216_2030.
    cases = [
        ("Female", "7 lb", None),
        ("Male", None, None),
        ("Female", "5 lb", TWINS),
        (None, None, TWINS),
        (None, None, None),
    ]
    expected = {}
    for gender, weight, babies in cases:
        row_id = connection.execute(
            text(
                """
                INSERT INTO surrogates (
                    organization_id, stage_id, status_label, owner_type, owner_id,
                    surrogate_number, full_name, email, email_hash, updated_at,
                    delivery_baby_gender, delivery_baby_weight, delivery_babies
                ) VALUES (
                    :org, :stage, 'New', 'user', :owner, :number, 'Delivery',
                    'delivery@example.com', :hash, :frozen, :gender, :weight, :babies
                ) RETURNING id
                """
            ),
            {
                "org": org,
                "stage": stage,
                "owner": uuid.uuid4(),
                "number": f"S{uuid.uuid4().hex[:8]}",
                "hash": uuid.uuid4().hex * 2,
                "frozen": FROZEN,
                "gender": encrypt_value(gender) if gender else None,
                "weight": encrypt_value(weight) if weight else None,
                "babies": encrypt_value(json.dumps(babies)) if babies else None,
            },
        ).scalar_one()
        expected[row_id] = babies
    return expected


def _columns(connection):
    return {col["name"] for col in inspect(connection).get_columns("surrogates")}


def _babies(raw):
    if raw is None:
        return None
    assert raw.startswith("enc:")
    return json.loads(decrypt_value(raw))


def test_drop_keeps_deleted_babies_deleted_and_downgrade_restores_first_baby(db_engine):
    with db_engine.connect() as connection:
        transaction = connection.begin()
        config = _alembic_config(connection)
        try:
            command.downgrade(config, PREVIOUS)
            assert LEGACY_COLUMNS <= _columns(connection)
            expected = _seed(connection)
            command.upgrade(config, REVISION)

            assert not LEGACY_COLUMNS & _columns(connection)
            for row_id, babies in expected.items():
                raw, updated_at = connection.execute(
                    text("SELECT delivery_babies, updated_at FROM surrogates WHERE id = :id"),
                    {"id": row_id},
                ).one()
                assert updated_at == FROZEN
                assert _babies(raw) == babies

            command.downgrade(config, PREVIOUS)
            assert LEGACY_COLUMNS <= _columns(connection)
            for row_id, babies in expected.items():
                gender, weight, raw, updated_at = connection.execute(
                    text(
                        "SELECT delivery_baby_gender, delivery_baby_weight, delivery_babies, "
                        "updated_at FROM surrogates WHERE id = :id"
                    ),
                    {"id": row_id},
                ).one()
                assert updated_at == FROZEN
                assert _babies(raw) == babies
                first = babies[0] if babies else {}
                assert decrypt_value(gender) == first.get("gender")
                assert decrypt_value(weight) == first.get("weight")

            # The downgrade write-back skips both triggers, then enables them again.
            changed_at, indexed = connection.execute(
                text(
                    "UPDATE surrogates SET full_name = 'Orchid' WHERE id = :id "
                    "RETURNING updated_at, search_vector @@ plainto_tsquery('english', 'Orchid')"
                ),
                {"id": next(iter(expected))},
            ).one()
            assert changed_at > FROZEN
            assert indexed
        finally:
            transaction.rollback()


def test_upgrade_fails_fast_on_a_busy_table_and_changes_nothing(db_engine):
    # A committed PREVIOUS schema is visible to a second session, so this test uses its
    # own database and never changes the shared test database.
    database_name = f"test_drop_single_baby_{uuid.uuid4().hex}"
    quoted_database = f'"{database_name}"'
    admin_engine = create_engine(db_engine.url.set(database="postgres"), poolclass=NullPool)
    isolated_engine = create_engine(db_engine.url.set(database=database_name), poolclass=NullPool)
    with admin_engine.connect().execution_options(isolation_level="AUTOCOMMIT") as connection:
        connection.execute(text(f"CREATE DATABASE {quoted_database}"))
    try:
        with isolated_engine.connect() as migrator, isolated_engine.connect() as reader:
            config = _alembic_config(migrator)
            command.upgrade(config, PREVIOUS)
            migrator.commit()

            reader.begin()
            reader.execute(text("SELECT count(*) FROM surrogates")).scalar_one()

            with pytest.raises(OperationalError) as error:
                command.upgrade(config, REVISION)
            assert error.value.orig.sqlstate == "55P03"  # lock_not_available
            migrator.rollback()
            reader.rollback()

            version = migrator.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
            assert version == PREVIOUS
            assert LEGACY_COLUMNS <= _columns(migrator)
            migrator.rollback()
    finally:
        isolated_engine.dispose()
        with admin_engine.connect().execution_options(isolation_level="AUTOCOMMIT") as connection:
            connection.execute(text(f"DROP DATABASE IF EXISTS {quoted_database}"))
        admin_engine.dispose()
