"""Set every data retention policy to inactive.

The rows and their retention days stay, so an owner can activate a policy again.
Downgrade changes nothing, because the earlier active state is not recorded.

Revision ID: 20261228_1300_deactivate_retention_policies
Revises: 20261217_1000_drop_single_baby_columns
"""

from alembic import op

revision = "20261228_1300_deactivate_retention_policies"
down_revision = "20261217_1000_drop_single_baby_columns"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "UPDATE data_retention_policies SET is_active = FALSE, updated_at = now() WHERE is_active"
    )


def downgrade() -> None:
    pass
