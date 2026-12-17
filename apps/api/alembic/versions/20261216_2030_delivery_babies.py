"""Store delivery details per baby.

Downgrade keeps only the first baby's gender and weight. It loses all names,
lengths and babies after the first.

Revision ID: 20261216_2030_delivery_babies
Revises: 20261104_1220_surrogate_meta_ad_name
"""

import json
from contextlib import contextmanager

import sqlalchemy as sa

from alembic import op
from app.core.encryption import decrypt_value, encrypt_value

revision = "20261216_2030_delivery_babies"
down_revision = "20261104_1220_surrogate_meta_ad_name"
branch_labels = None
depends_on = None

BACKFILL_SKIPPED_TRIGGERS = ("update_cases_updated_at", "surrogates_search_vector_trigger")


def _legacy_value(raw: str | None) -> str | None:
    if not raw:
        return None
    return decrypt_value(raw).strip() or None


def _backfill(connection: sa.Connection) -> None:
    query = sa.text(
        "SELECT id, delivery_baby_gender, delivery_baby_weight FROM surrogates "
        "WHERE delivery_baby_gender IS NOT NULL OR delivery_baby_weight IS NOT NULL"
    ).execution_options(yield_per=500)
    update = sa.text("UPDATE surrogates SET delivery_babies = :babies WHERE id = :id")
    with connection.execute(query) as rows:
        for batch in rows.partitions():
            updates = []
            for surrogate_id, raw_gender, raw_weight in batch:
                gender = _legacy_value(raw_gender)
                weight = _legacy_value(raw_weight)
                if gender or weight:
                    baby = {"name": None, "gender": gender, "weight": weight, "length": None}
                    updates.append(
                        {"id": surrogate_id, "babies": encrypt_value(json.dumps([baby]))}
                    )
            if updates:
                connection.execute(update, updates)


def _restore_legacy_values(connection: sa.Connection) -> None:
    query = sa.text(
        "SELECT id, delivery_babies FROM surrogates WHERE delivery_babies IS NOT NULL "
        "OR delivery_baby_gender IS NOT NULL OR delivery_baby_weight IS NOT NULL"
    ).execution_options(yield_per=500)
    update = sa.text(
        "UPDATE surrogates SET delivery_baby_gender = :gender, delivery_baby_weight = :weight "
        "WHERE id = :id"
    )
    with connection.execute(query) as rows:
        for batch in rows.partitions():
            updates = []
            for surrogate_id, raw in batch:
                babies = json.loads(decrypt_value(raw)) if raw else None
                first = babies[0] if babies else {}
                gender, weight = first.get("gender"), first.get("weight")
                updates.append(
                    {
                        "id": surrogate_id,
                        "gender": encrypt_value(gender) if gender else None,
                        "weight": encrypt_value(weight) if weight else None,
                    }
                )
            connection.execute(update, updates)


@contextmanager
def _skip_backfill_triggers():
    # ALTER TABLE blocks concurrent writes. Transactional DDL restores triggers on failure.
    for trigger in BACKFILL_SKIPPED_TRIGGERS:
        op.execute(f"ALTER TABLE surrogates DISABLE TRIGGER {trigger}")
    yield
    for trigger in BACKFILL_SKIPPED_TRIGGERS:
        op.execute(f"ALTER TABLE surrogates ENABLE TRIGGER {trigger}")


def upgrade() -> None:
    op.execute("SET LOCAL lock_timeout = '3s'")
    op.add_column("surrogates", sa.Column("delivery_babies", sa.Text(), nullable=True))
    # Keep both legacy columns for older app versions until a later migration.
    with _skip_backfill_triggers():
        _backfill(op.get_bind())


def downgrade() -> None:
    op.execute("SET LOCAL lock_timeout = '3s'")
    # Take the drop_column lock first, so a busy table fails before the write-back.
    op.execute("LOCK TABLE surrogates IN ACCESS EXCLUSIVE MODE")
    with _skip_backfill_triggers():
        _restore_legacy_values(op.get_bind())
    op.drop_column("surrogates", "delivery_babies")
