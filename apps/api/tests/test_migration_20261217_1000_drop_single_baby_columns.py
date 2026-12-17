"""Legacy single-baby values move into delivery_babies before both columns drop."""

import json
import uuid
from datetime import UTC, datetime
from pathlib import Path

from alembic.config import Config
from sqlalchemy import inspect, text

from alembic import command
from app.core.encryption import decrypt_value, encrypt_value

PREVIOUS = "20261216_2030_delivery_babies"
REVISION = "20261217_1000_drop_single_baby_columns"
FROZEN = datetime(2020, 1, 1, tzinfo=UTC)
LEGACY_COLUMNS = {"delivery_baby_gender", "delivery_baby_weight"}
TWINS = [
    {"name": "First", "gender": "Male", "weight": "8 lb", "length": "20 in"},
    {"name": "Second", "gender": "Female", "weight": "6 lb", "length": "18 in"},
]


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
    # (legacy gender, legacy weight, stored babies, babies expected after upgrade)
    cases = [
        (" Female ", " 7 lb ", None, [_baby("Female", "7 lb")]),
        ("Male", None, None, [_baby("Male", None)]),
        (" ", "3 kg", None, [_baby(None, "3 kg")]),
        ("", "  ", None, None),
        (None, None, None, None),
        ("Female", "5 lb", TWINS, TWINS),
        (None, None, TWINS, TWINS),
    ]
    expected = {}
    for gender, weight, babies, after in cases:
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
                "gender": encrypt_value(gender) if gender else gender,
                "weight": encrypt_value(weight) if weight else weight,
                "babies": encrypt_value(json.dumps(babies)) if babies else None,
            },
        ).scalar_one()
        expected[row_id] = after
    return expected


def _baby(gender, weight):
    return {"name": None, "gender": gender, "weight": weight, "length": None}


def _columns(connection):
    return {col["name"] for col in inspect(connection).get_columns("surrogates")}


def _babies(raw):
    if raw is None:
        return None
    assert raw.startswith("enc:")
    return json.loads(decrypt_value(raw))


def test_drop_single_baby_columns_copies_null_rows_and_downgrades(db_engine):
    with db_engine.connect() as connection:
        transaction = connection.begin()
        config = Config()
        config.set_main_option(
            "script_location", str(Path(__file__).resolve().parents[1] / "alembic")
        )
        config.attributes["connection"] = connection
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

            # A normal edit after upgrade must fire both triggers again.
            edited = next(iter(expected))
            changed_at, indexed = connection.execute(
                text(
                    "UPDATE surrogates SET full_name = 'Orchid' WHERE id = :id "
                    "RETURNING updated_at, search_vector @@ plainto_tsquery('english', 'Orchid')"
                ),
                {"id": edited},
            ).one()
            assert changed_at > FROZEN
            assert indexed
            timestamps = dict(
                connection.execute(
                    text("SELECT id, updated_at FROM surrogates WHERE id = ANY(:ids)"),
                    {"ids": list(expected)},
                ).all()
            )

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
                assert updated_at == timestamps[row_id]
                assert _babies(raw) == babies
                first = babies[0] if babies else {}
                assert decrypt_value(gender) == first.get("gender")
                assert decrypt_value(weight) == first.get("weight")
        finally:
            transaction.rollback()
