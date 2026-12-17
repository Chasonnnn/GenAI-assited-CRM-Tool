import uuid
from datetime import date, datetime
from uuid import UUID
from zoneinfo import ZoneInfo

import pytest

from app.db.models import Surrogate
from app.services import pipeline_service

BABIES = [
    {"name": "First", "gender": "Male", "weight": "6 lb 8 oz", "length": "18 in"},
    {"name": "Second", "gender": "Female", "weight": "7 lb 2 oz", "length": None},
]


def _get_stage(db, org_id, slug: str):
    pipeline = pipeline_service.get_or_create_default_pipeline(db, org_id)
    stage = pipeline_service.get_stage_by_slug(db, pipeline.id, slug)
    assert stage is not None
    return stage


async def _create_surrogate(authed_client, **fields):
    response = await authed_client.post(
        "/surrogates",
        json={
            "full_name": "Delivery Date Test",
            "email": f"delivery-{uuid.uuid4().hex[:8]}@example.com",
            **fields,
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def _org_today(org_timezone: str | None) -> str:
    tz_name = org_timezone or "America/Los_Angeles"
    return datetime.now(ZoneInfo(tz_name)).date().isoformat()


@pytest.mark.asyncio
async def test_setting_actual_delivery_date_advances_stage(authed_client, db, test_auth):
    surrogate = await _create_surrogate(authed_client)
    delivered_stage = _get_stage(db, test_auth.org.id, "delivered")
    today = _org_today(test_auth.org.timezone)

    response = await authed_client.patch(
        f"/surrogates/{surrogate['id']}",
        json={"actual_delivery_date": today},
    )
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload.get("actual_delivery_date") == today

    surrogate_row = db.query(Surrogate).filter(Surrogate.id == UUID(surrogate["id"])).first()
    assert surrogate_row is not None
    assert surrogate_row.stage_id == delivered_stage.id


@pytest.mark.asyncio
async def test_delivered_stage_sets_actual_delivery_date_when_missing(authed_client, db, test_auth):
    surrogate = await _create_surrogate(authed_client)
    delivered_stage = _get_stage(db, test_auth.org.id, "delivered")
    today = _org_today(test_auth.org.timezone)

    response = await authed_client.patch(
        f"/surrogates/{surrogate['id']}/status",
        json={"stage_id": str(delivered_stage.id), "effective_at": today},
    )
    assert response.status_code == 200, response.text

    surrogate_row = db.query(Surrogate).filter(Surrogate.id == UUID(surrogate["id"])).first()
    assert surrogate_row is not None
    assert surrogate_row.actual_delivery_date == date.fromisoformat(today)


@pytest.mark.asyncio
async def test_delivered_stage_syncs_delivery_outcome_fields(authed_client, db, test_auth):
    surrogate = await _create_surrogate(authed_client)
    delivered_stage = _get_stage(db, test_auth.org.id, "delivered")
    today = _org_today(test_auth.org.timezone)

    response = await authed_client.patch(
        f"/surrogates/{surrogate['id']}/status",
        json={
            "stage_id": str(delivered_stage.id),
            "effective_at": today,
            "delivery_babies": BABIES,
        },
    )
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["surrogate"]["delivery_babies"] == BABIES

    surrogate_row = db.query(Surrogate).filter(Surrogate.id == UUID(surrogate["id"])).first()
    assert surrogate_row is not None
    assert surrogate_row.delivery_babies == BABIES


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "fields, expected",
    [
        ({}, BABIES),
        ({"delivery_babies": None}, BABIES),
        ({"delivery_babies": []}, []),
        ({"delivery_babies": BABIES[1:]}, BABIES[1:]),
    ],
    ids=["omitted", "null", "clear", "replace"],
)
async def test_delivered_stage_updates_only_supplied_babies(
    authed_client, db, test_auth, fields, expected
):
    surrogate = await _create_surrogate(authed_client, delivery_babies=BABIES)
    delivered = _get_stage(db, test_auth.org.id, "delivered")
    response = await authed_client.patch(
        f"/surrogates/{surrogate['id']}/status", json={"stage_id": str(delivered.id), **fields}
    )
    assert response.status_code == 200, response.text
    assert response.json()["surrogate"]["delivery_babies"] == expected
    db.expire_all()
    row = db.get(Surrogate, UUID(surrogate["id"]))
    assert row.stage_id == delivered.id
    assert row.delivery_babies == (expected or None)


@pytest.mark.asyncio
async def test_delivery_outcome_fields_saved(authed_client, db, test_auth):
    surrogate = await _create_surrogate(authed_client)
    today = _org_today(test_auth.org.timezone)

    response = await authed_client.patch(
        f"/surrogates/{surrogate['id']}",
        json={
            "actual_delivery_date": today,
            "delivery_babies": BABIES[1:],
        },
    )
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["delivery_babies"] == BABIES[1:]

    surrogate_row = db.query(Surrogate).filter(Surrogate.id == UUID(surrogate["id"])).first()
    assert surrogate_row is not None
    assert surrogate_row.delivery_babies == BABIES[1:]
    assert surrogate_row.actual_delivery_date == date.fromisoformat(today)


@pytest.mark.asyncio
async def test_renamed_delivered_stage_still_syncs_delivery_outcome_fields(
    authed_client, db, test_auth
):
    surrogate = await _create_surrogate(authed_client)
    delivered_stage = _get_stage(db, test_auth.org.id, "delivered")
    delivered_stage.slug = "birth_complete"
    db.commit()
    today = _org_today(test_auth.org.timezone)

    response = await authed_client.patch(
        f"/surrogates/{surrogate['id']}/status",
        json={
            "stage_id": str(delivered_stage.id),
            "effective_at": today,
            "delivery_babies": BABIES,
        },
    )
    assert response.status_code == 200, response.text

    surrogate_row = db.query(Surrogate).filter(Surrogate.id == UUID(surrogate["id"])).first()
    assert surrogate_row is not None
    assert surrogate_row.stage_id == delivered_stage.id
    assert surrogate_row.delivery_babies == BABIES
