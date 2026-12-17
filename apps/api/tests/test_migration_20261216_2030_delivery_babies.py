"""Legacy delivery data survives upgrade and downgrade without a surrogate edit."""

import json
import uuid
from datetime import UTC, datetime
from pathlib import Path

from alembic.config import Config
from sqlalchemy import inspect, text

from alembic import command
from app.core.encryption import decrypt_value, encrypt_value

PREVIOUS = "20261104_1220_surrogate_meta_ad_name"
REVISION = "20261216_2030_delivery_babies"
FROZEN = datetime(2020, 1, 1, tzinfo=UTC)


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
    cases = [
        (" Female ", " 7 lb ", "Female", "7 lb"),
        ("Male", None, "Male", None),
        (" ", "3 kg", None, "3 kg"),
        ("", "  ", None, None),
        (None, None, None, None),
    ]
    expected = {}
    for gender, weight, clean_gender, clean_weight in cases:
        legacy = (
            encrypt_value(gender) if gender else gender,
            encrypt_value(weight) if weight else weight,
        )
        row_id = connection.execute(
            text(
                """
                INSERT INTO surrogates (
                    organization_id, stage_id, status_label, owner_type, owner_id,
                    surrogate_number, full_name, email, email_hash, updated_at,
                    delivery_baby_gender, delivery_baby_weight
                ) VALUES (
                    :org, :stage, 'New', 'user', :owner, :number, 'Delivery',
                    'delivery@example.com', :hash, :frozen, :gender, :weight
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
                "gender": legacy[0],
                "weight": legacy[1],
            },
        ).scalar_one()
        baby = {"name": None, "gender": clean_gender, "weight": clean_weight, "length": None}
        expected[row_id] = [baby] if clean_gender or clean_weight else None
    return expected


def test_delivery_babies_backfill_and_downgrade(db_engine):
    with db_engine.connect() as connection:
        transaction = connection.begin()
        config = Config()
        config.set_main_option(
            "script_location", str(Path(__file__).resolve().parents[1] / "alembic")
        )
        config.attributes["connection"] = connection
        try:
            command.downgrade(config, PREVIOUS)
            expected = _seed(connection)
            command.upgrade(config, REVISION)

            for row_id, babies in expected.items():
                raw, updated_at = connection.execute(
                    text("SELECT delivery_babies, updated_at FROM surrogates WHERE id = :id"),
                    {"id": row_id},
                ).one()
                assert updated_at == FROZEN
                if babies is None:
                    assert raw is None
                else:
                    assert raw.startswith("enc:")
                    assert json.loads(decrypt_value(raw)) == babies

            edited, cleared, *_ = expected
            expected[edited] = [
                {"name": "First", "gender": "Male", "weight": "8 lb", "length": "20 in"},
                {"name": "Second", "gender": "Female", "weight": "6 lb", "length": "18 in"},
            ]
            # A normal edit after upgrade must fire both triggers again.
            changed_at, indexed = connection.execute(
                text(
                    "UPDATE surrogates SET delivery_babies = :babies, full_name = 'Orchid' "
                    "WHERE id = :id RETURNING updated_at, "
                    "search_vector @@ plainto_tsquery('english', 'Orchid')"
                ),
                {"id": edited, "babies": encrypt_value(json.dumps(expected[edited]))},
            ).one()
            assert changed_at > FROZEN
            assert indexed
            expected[cleared] = None
            connection.execute(
                text("UPDATE surrogates SET delivery_babies = NULL WHERE id = :id"),
                {"id": cleared},
            )
            timestamps = dict(
                connection.execute(
                    text("SELECT id, updated_at FROM surrogates WHERE id = ANY(:ids)"),
                    {"ids": list(expected)},
                ).all()
            )

            command.downgrade(config, PREVIOUS)
            assert "delivery_babies" not in {
                col["name"] for col in inspect(connection).get_columns("surrogates")
            }
            for row_id, babies in expected.items():
                gender, weight, updated_at = connection.execute(
                    text(
                        "SELECT delivery_baby_gender, delivery_baby_weight, updated_at "
                        "FROM surrogates WHERE id = :id"
                    ),
                    {"id": row_id},
                ).one()
                assert updated_at == timestamps[row_id]
                first = babies[0] if babies else {}
                assert decrypt_value(gender) == first.get("gender")
                assert decrypt_value(weight) == first.get("weight")
        finally:
            transaction.rollback()
