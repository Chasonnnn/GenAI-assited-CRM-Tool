"""Drop the single-baby delivery columns.

Upgrade copies nothing. 20261216_2030_delivery_babies already copied every
non-blank legacy gender and weight into delivery_babies, and production had no row
that 0.91.89 wrote after that copy. Since 0.91.90, removing all babies sets
delivery_babies to NULL and leaves the legacy columns as they were. So a NULL
delivery_babies beside a legacy value records a user deletion, and a copy would
bring the deleted details back.

Downgrade adds both columns back and fills them with the first baby's gender and
weight. delivery_babies stays, so the downgrade loses no stored data, but an app
older than 0.91.90 sees only the first baby's gender and weight. Names, lengths
and babies after the first are not in the restored columns. Legacy values that the
upgrade dropped on rows with a NULL delivery_babies do not come back.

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
    op.execute("LOCK TABLE surrogates IN ACCESS EXCLUSIVE MODE")
    op.drop_column("surrogates", "delivery_baby_weight")
    op.drop_column("surrogates", "delivery_baby_gender")


def downgrade() -> None:
    op.execute("SET LOCAL lock_timeout = '3s'")
    op.execute("LOCK TABLE surrogates IN ACCESS EXCLUSIVE MODE")
    op.add_column("surrogates", sa.Column("delivery_baby_gender", sa.Text(), nullable=True))
    op.add_column("surrogates", sa.Column("delivery_baby_weight", sa.Text(), nullable=True))
    with _skip_backfill_triggers():
        _restore_legacy_values(op.get_bind())
