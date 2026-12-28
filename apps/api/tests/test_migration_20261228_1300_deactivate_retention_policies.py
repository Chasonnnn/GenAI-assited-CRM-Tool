"""The upgrade turns off every retention policy and keeps the rows."""

from pathlib import Path
from uuid import uuid4

from alembic.config import Config
from sqlalchemy import text

from alembic import command

API_ROOT = Path(__file__).resolve().parents[1]
PREVIOUS_REVISION = "20261217_1000_drop_single_baby_columns"
REVISION = "20261228_1300_deactivate_retention_policies"


def test_upgrade_turns_off_every_policy_and_keeps_the_rows(db_engine) -> None:
    with db_engine.connect() as connection:
        transaction = connection.begin()
        config = Config()
        config.set_main_option("script_location", str(API_ROOT / "alembic"))
        config.attributes["connection"] = connection
        try:
            command.downgrade(config, PREVIOUS_REVISION)
            org_ids = [uuid4(), uuid4()]
            for org_id in org_ids:
                connection.execute(
                    text("INSERT INTO organizations (id, name, slug) VALUES (:id, 'Org', :slug)"),
                    {"id": org_id, "slug": f"org-{org_id.hex[:8]}"},
                )
                for entity_type, days, active in (
                    ("donors", 2190, True),
                    ("donor_leads", 2190, True),
                    ("tickets", 2557, False),
                ):
                    connection.execute(
                        text(
                            "INSERT INTO data_retention_policies "
                            "(organization_id, entity_type, retention_days, is_active) "
                            "VALUES (:org_id, :entity_type, :days, :active)"
                        ),
                        {
                            "org_id": org_id,
                            "entity_type": entity_type,
                            "days": days,
                            "active": active,
                        },
                    )

            command.upgrade(config, REVISION)

            for org_id in org_ids:
                rows = connection.execute(
                    text(
                        "SELECT entity_type, retention_days, is_active "
                        "FROM data_retention_policies WHERE organization_id = :org_id "
                        "ORDER BY entity_type"
                    ),
                    {"org_id": org_id},
                ).all()
                assert [tuple(row) for row in rows] == [
                    ("donor_leads", 2190, False),
                    ("donors", 2190, False),
                    ("tickets", 2557, False),
                ]
        finally:
            transaction.rollback()
