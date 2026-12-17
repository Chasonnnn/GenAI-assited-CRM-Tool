"""Per-baby delivery details belong to one organization-scoped surrogate."""

import json
import logging
import uuid
from datetime import UTC, datetime
from unittest.mock import Mock

import pytest
from sqlalchemy import text

from app.core.encryption import encrypt_value
from app.db.enums import Role
from app.db.models import (
    AuditLog,
    Organization,
    StatusChangeRequest,
    Surrogate,
    SurrogateActivityLog,
)
from app.db.types import EncryptedJSON
from app.services import workflow_triggers
from tests.test_surrogate_delivery_date import BABIES, _create_surrogate, _get_stage
from tests.test_surrogate_status_changes import _client_for_role

EMPTY = dict.fromkeys(("name", "gender", "weight", "length"))


def test_encrypted_json_round_trip():
    column = EncryptedJSON()
    raw = column.process_bind_param(BABIES, None)
    assert raw.startswith("enc:")
    assert json.dumps(BABIES) not in raw
    assert column.process_result_value(raw, None) == BABIES
    assert column.process_bind_param(None, None) is None
    assert column.process_bind_param([], None) is None
    assert column.process_result_value(None, None) is None


def _raw_babies(db, surrogate_id):
    return db.execute(
        text("SELECT delivery_babies FROM surrogates WHERE id = :id"), {"id": surrogate_id}
    ).scalar_one()


@pytest.mark.asyncio
async def test_create_normalizes_and_encrypts_babies(authed_client, db):
    first = {"name": "  Alex  ", "gender": "  ", "weight": " 6 lb ", "length": " 18 in "}
    expected = [{"name": "Alex", "gender": None, "weight": "6 lb", "length": "18 in"}, BABIES[1]]
    created = await _create_surrogate(
        authed_client, delivery_babies=[first, {**EMPTY, "name": "\t "}, BABIES[1]]
    )
    assert created["delivery_babies"] == expected
    raw = _raw_babies(db, uuid.UUID(created["id"]))
    assert raw.startswith("enc:")
    assert json.dumps(expected) not in raw
    db.expire_all()
    read = await authed_client.get(f"/surrogates/{created['id']}")
    assert read.status_code == 200, read.text
    assert read.json()["delivery_babies"] == expected


@pytest.mark.asyncio
async def test_request_limits_apply_before_empty_babies_are_dropped(
    authed_client, db, test_auth, subtests
):
    created = await _create_surrogate(authed_client)
    assert created["delivery_babies"] == []
    path = f"/surrogates/{created['id']}"
    delivered = _get_stage(db, test_auth.org.id, "delivered")
    invalid = {"count": [EMPTY] * 7}
    for field, limit in (("name", 100), ("gender", 50), ("weight", 50), ("length", 50)):
        invalid[field] = [{**EMPTY, field: "x" * (limit + 1)}]
    for field, babies in invalid.items():
        with subtests.test(field=field):
            response = await authed_client.patch(path, json={"delivery_babies": babies})
            assert response.status_code == 422, response.text
    status = await authed_client.patch(
        f"{path}/status", json={"stage_id": str(delivered.id), "delivery_babies": [EMPTY] * 7}
    )
    assert status.status_code == 422, status.text
    create = await authed_client.post(
        "/surrogates",
        json={
            "full_name": "Delivery Test",
            "email": "limits@example.com",
            "delivery_babies": [EMPTY] * 7,
        },
    )
    assert create.status_code == 422, create.text
    valid = [{**BABIES[0], "name": "x" * 100, "length": "y" * 50}] * 6
    response = await authed_client.patch(path, json={"delivery_babies": valid})
    assert response.status_code == 200, response.text
    assert response.json()["delivery_babies"] == valid


@pytest.mark.asyncio
@pytest.mark.parametrize("clear", [None, [], [EMPTY]], ids=["null", "empty", "blank"])
async def test_patch_replaces_preserves_and_clears_babies(authed_client, db, clear):
    created = await _create_surrogate(authed_client, delivery_babies=BABIES)
    path = f"/surrogates/{created['id']}"
    replacement = [{**BABIES[1], "weight": "  8 lb ", "length": " "}, EMPTY]
    expected = [{**BABIES[1], "weight": "8 lb"}]
    replaced = await authed_client.patch(path, json={"delivery_babies": replacement})
    assert replaced.status_code == 200, replaced.text
    assert replaced.json()["delivery_babies"] == expected
    omitted = await authed_client.patch(path, json={"state": "CA"})
    assert omitted.status_code == 200, omitted.text
    assert omitted.json()["delivery_babies"] == expected
    cleared = await authed_client.patch(path, json={"delivery_babies": clear})
    assert cleared.status_code == 200, cleared.text
    assert cleared.json()["delivery_babies"] == []
    assert _raw_babies(db, uuid.UUID(created["id"])) is None


@pytest.mark.asyncio
async def test_baby_changes_record_only_field_and_action(
    authed_client, db, test_auth, monkeypatch, caplog
):
    caplog.set_level(logging.DEBUG)
    created = await _create_surrogate(authed_client)
    surrogate_id = uuid.UUID(created["id"])
    trigger = Mock()
    monkeypatch.setattr(workflow_triggers, "trigger_surrogate_updated", trigger)
    baby = {field: f"private-{field}-value" for field in EMPTY}
    for _ in range(2):
        response = await authed_client.patch(
            f"/surrogates/{surrogate_id}", json={"delivery_babies": [baby]}
        )
        assert response.status_code == 200, response.text
    trigger.assert_called_once()
    assert trigger.call_args.args[2] == ["delivery_babies"]
    activity = db.query(SurrogateActivityLog).filter_by(surrogate_id=surrogate_id)
    assert activity.filter_by(activity_type="pregnancy_dates_updated").one().details == {}
    assert activity.filter_by(activity_type="info_edited").one().details == {
        "changes": {"delivery_babies": {"action": "updated"}}
    }
    audits = db.query(AuditLog).filter_by(organization_id=test_auth.org.id)
    assert audits.filter_by(event_type="surrogate_updated", target_id=surrogate_id).count() == 2
    details = json.dumps([row.details for row in [*activity, *audits]])
    for value in baby.values():
        assert value not in details
        assert value not in caplog.text


@pytest.mark.asyncio
async def test_approved_delivery_preserves_stored_babies(authed_client, db, test_auth):
    created = await _create_surrogate(authed_client, delivery_babies=BABIES)
    surrogate_id = uuid.UUID(created["id"])
    delivered = _get_stage(db, test_auth.org.id, "delivered")
    request = StatusChangeRequest(
        organization_id=test_auth.org.id,
        entity_type="surrogate",
        entity_id=surrogate_id,
        target_stage_id=delivered.id,
        effective_at=datetime.now(UTC),
        reason="Delivered",
        requested_by_user_id=test_auth.user.id,
    )
    db.add(request)
    db.commit()
    async with _client_for_role(db, test_auth.org.id, Role.DEVELOPER) as (_, approver):
        response = await approver.post(f"/status-change-requests/{request.id}/approve")
        assert response.status_code == 200, response.text
    db.expire_all()
    row = db.get(Surrogate, surrogate_id)
    assert row.stage_id == delivered.id
    assert row.actual_delivery_date is not None
    assert row.delivery_babies == BABIES


@pytest.mark.asyncio
async def test_foreign_member_cannot_read_or_replace_babies(authed_client, db):
    created = await _create_surrogate(authed_client, delivery_babies=BABIES)
    surrogate_id = uuid.UUID(created["id"])
    other = Organization(name="Other agency", slug=uuid.uuid4().hex)
    db.add(other)
    db.flush()
    async with _client_for_role(db, other.id, Role.DEVELOPER) as (_, client):
        path = f"/surrogates/{surrogate_id}"
        assert (await client.get(path)).status_code == 404
        denied = await client.patch(path, json={"delivery_babies": []})
        assert denied.status_code == 404, denied.text
    db.expunge(db.get(Surrogate, surrogate_id))
    assert db.get(Surrogate, surrogate_id).delivery_babies == BABIES


def _legacy_columns(db, surrogate_id):
    return db.execute(
        text("SELECT delivery_baby_gender, delivery_baby_weight FROM surrogates WHERE id = :id"),
        {"id": surrogate_id},
    ).one()


def test_both_alembic_contexts_filter_retired_columns():
    import ast
    from pathlib import Path

    env = Path(__file__).resolve().parents[1] / "alembic" / "env.py"
    calls = [
        node
        for node in ast.walk(ast.parse(env.read_text()))
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "configure"
    ]

    assert len(calls) == 2  # offline and online
    for call in calls:
        assert "include_object" in {keyword.arg for keyword in call.keywords}


def test_model_no_longer_maps_single_baby_columns():
    columns = Surrogate.__table__.columns
    assert "delivery_baby_gender" not in columns
    assert "delivery_baby_weight" not in columns


@pytest.mark.asyncio
async def test_row_with_legacy_baby_columns_reads_and_updates(authed_client, db):
    created = await _create_surrogate(authed_client, delivery_babies=BABIES)
    surrogate_id = uuid.UUID(created["id"])
    legacy = (encrypt_value("Female"), encrypt_value("7 lb"))
    db.execute(
        text(
            "UPDATE surrogates SET delivery_baby_gender = :gender, "
            "delivery_baby_weight = :weight WHERE id = :id"
        ),
        {"gender": legacy[0], "weight": legacy[1], "id": surrogate_id},
    )
    db.flush()
    db.expire_all()
    path = f"/surrogates/{surrogate_id}"
    read = await authed_client.get(path)
    assert read.status_code == 200, read.text
    assert read.json()["delivery_babies"] == BABIES
    assert "delivery_baby_gender" not in read.json()
    listed = await authed_client.get("/surrogates")
    assert listed.status_code == 200, listed.text
    updated = await authed_client.patch(path, json={"state": "CA"})
    assert updated.status_code == 200, updated.text
    assert updated.json()["delivery_babies"] == BABIES
    assert _legacy_columns(db, surrogate_id) == legacy
