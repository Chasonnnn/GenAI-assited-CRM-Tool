"""Drop the single-baby delivery columns.

Upgrade first copies the legacy gender and weight into delivery_babies for rows
where delivery_babies is still NULL. During the 0.91.90 rollout the previous app
could write the legacy columns after the 20261216_2030 backfill. Upgrade never
overwrites a non-NULL delivery_babies, so it loses legacy values that differ from
delivery_babies on such a row.

Downgrade adds both columns back and fills them with the first baby's gender and
weight. delivery_babies stays, so the downgrade loses no stored data, but an app
older than 0.91.90 sees only the first baby's gender and weight. Names, lengths
and babies after the first are not in the restored columns.

Revision ID: 20261217_1000_drop_single_baby_columns
Revises: 20261216_2030_delivery_babies
"""

import json
from contextlib import contextmanager

import sqlalchemy as sa

from alembic import op
from app.core.encryption import decrypt_value, encrypt_value

revision = "20261217_1000_drop_single_baby_columns"
down_revision = "20261216_2030_delivery_babies"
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
        "WHERE delivery_babies IS NULL "
        "AND (delivery_baby_gender IS NOT NULL OR delivery_baby_weight IS NOT NULL)"
    ).execution_options(yield_per=500)
    update = sa.text(
        "UPDATE surrogates SET delivery_babies = :babies WHERE id = :id AND delivery_babies IS NULL"
    )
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
        "SELECT id, delivery_babies FROM surrogates WHERE delivery_babies IS NOT NULL"
    ).execution_options(yield_per=500)
    update = sa.text(
        "UPDATE surrogates SET delivery_baby_gender = :gender, delivery_baby_weight = :weight "
        "WHERE id = :id"
    )
    with connection.execute(query) as rows:
        for batch in rows.partitions():
            updates = []
            for surrogate_id, raw in batch:
                babies = json.loads(decrypt_value(raw))
                first = babies[0] if babies else {}
                gender, weight = first.get("gender"), first.get("weight")
                if gender or weight:
                    updates.append(
                        {
                            "id": surrogate_id,
                            "gender": encrypt_value(gender) if gender else None,
                            "weight": encrypt_value(weight) if weight else None,
                        }
                    )
            if updates:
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
    # Take the drop_column lock first, so a busy table fails before the copy and no
    # write to the legacy columns lands between the copy and the drop.
    op.execute("LOCK TABLE surrogates IN ACCESS EXCLUSIVE MODE")
    with _skip_backfill_triggers():
        _backfill(op.get_bind())
    op.drop_column("surrogates", "delivery_baby_weight")
    op.drop_column("surrogates", "delivery_baby_gender")


def downgrade() -> None:
    op.execute("SET LOCAL lock_timeout = '3s'")
    op.execute("LOCK TABLE surrogates IN ACCESS EXCLUSIVE MODE")
    op.add_column("surrogates", sa.Column("delivery_baby_gender", sa.Text(), nullable=True))
    op.add_column("surrogates", sa.Column("delivery_baby_weight", sa.Text(), nullable=True))
    with _skip_backfill_triggers():
        _restore_legacy_values(op.get_bind())
