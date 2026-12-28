import uuid

import pytest

from app.db.enums import Role
from app.db.models import Membership, Organization, Queue, QueueMember, User


@pytest.mark.asyncio
async def test_case_create_sets_owner_fields(authed_client, test_auth):
    resp = await authed_client.post(
        "/surrogates",
        json={
            "full_name": "Jane Queue Test",
            "email": f"jane-{uuid.uuid4().hex[:8]}@example.com",
        },
    )
    assert resp.status_code == 201, resp.text

    data = resp.json()
    assert data["owner_type"] == "user"
    assert data["owner_id"] == str(test_auth.user.id)


@pytest.mark.asyncio
async def test_case_create_assign_to_user_false_uses_queue(authed_client, db, test_org):
    resp = await authed_client.post(
        "/surrogates",
        json={
            "full_name": "Unassigned Case",
            "email": f"unassigned-{uuid.uuid4().hex[:8]}@example.com",
            "assign_to_user": False,
        },
    )
    assert resp.status_code == 201, resp.text

    data = resp.json()
    from app.services import queue_service

    default_queue = queue_service.get_or_create_default_queue(db, test_org.id)
    assert data["owner_type"] == "queue"
    assert data["owner_id"] == str(default_queue.id)


def test_system_case_defaults_to_unassigned_queue(db, test_org):
    from app.schemas.surrogate import SurrogateCreate
    from app.services import queue_service, surrogate_service

    case = surrogate_service.create_surrogate(
        db=db,
        org_id=test_org.id,
        user_id=None,
        data=SurrogateCreate(
            full_name="System Lead",
            email=f"system-{uuid.uuid4().hex[:8]}@example.com",
        ),
    )

    default_queue = queue_service.get_or_create_default_queue(db, test_org.id)
    assert case.owner_type == "queue"
    assert case.owner_id == default_queue.id


@pytest.mark.asyncio
async def test_queue_assign_claim_release_flow(authed_client):
    # Create two queues
    q1 = await authed_client.post(
        "/queues", json={"name": f"Queue A {uuid.uuid4().hex[:6]}", "description": ""}
    )
    assert q1.status_code == 201, q1.text
    queue_a = q1.json()

    q2 = await authed_client.post(
        "/queues", json={"name": f"Queue B {uuid.uuid4().hex[:6]}", "description": ""}
    )
    assert q2.status_code == 201, q2.text
    queue_b = q2.json()

    # Create a case (user-owned by default)
    c = await authed_client.post(
        "/surrogates",
        json={
            "full_name": "Claim Flow",
            "email": f"claim-{uuid.uuid4().hex[:8]}@example.com",
        },
    )
    assert c.status_code == 201, c.text
    surrogate_id = c.json()["id"]

    # Assign to queue A
    assign = await authed_client.post(
        f"/queues/surrogates/{surrogate_id}/assign", json={"queue_id": queue_a["id"]}
    )
    assert assign.status_code == 200, assign.text

    after_assign = await authed_client.get(f"/surrogates/{surrogate_id}")
    assert after_assign.status_code == 200, after_assign.text
    data = after_assign.json()
    assert data["owner_type"] == "queue"
    assert data["owner_id"] == queue_a["id"]

    # Claim from queue
    claim = await authed_client.post(f"/queues/surrogates/{surrogate_id}/claim")
    assert claim.status_code == 200, claim.text

    after_claim = await authed_client.get(f"/surrogates/{surrogate_id}")
    assert after_claim.status_code == 200, after_claim.text
    data = after_claim.json()
    assert data["owner_type"] == "user"
    assert data["owner_id"] is not None

    # Release to queue B
    release = await authed_client.post(
        f"/queues/surrogates/{surrogate_id}/release", json={"queue_id": queue_b["id"]}
    )
    assert release.status_code == 200, release.text

    after_release = await authed_client.get(f"/surrogates/{surrogate_id}")
    assert after_release.status_code == 200, after_release.text
    data = after_release.json()
    assert data["owner_type"] == "queue"
    assert data["owner_id"] == queue_b["id"]


@pytest.mark.asyncio
async def test_queue_members_endpoints_return_user_display_name(authed_client, test_auth):
    create_resp = await authed_client.post(
        "/queues",
        json={"name": f"Queue Members {uuid.uuid4().hex[:6]}", "description": ""},
    )
    assert create_resp.status_code == 201, create_resp.text
    queue_id = create_resp.json()["id"]

    add_member_resp = await authed_client.post(
        f"/queues/{queue_id}/members",
        json={"user_id": str(test_auth.user.id)},
    )
    assert add_member_resp.status_code == 201, add_member_resp.text
    assert add_member_resp.json()["user_name"] == test_auth.user.display_name

    list_members_resp = await authed_client.get(f"/queues/{queue_id}/members")
    assert list_members_resp.status_code == 200, list_members_resp.text

    members = list_members_resp.json()
    assert len(members) == 1
    assert members[0]["user_id"] == str(test_auth.user.id)
    assert members[0]["user_name"] == test_auth.user.display_name


@pytest.mark.asyncio
async def test_remove_queue_member_rejects_queue_of_another_organization(authed_client, db):
    org = Organization(id=uuid.uuid4(), name="Other", slug=f"other-{uuid.uuid4().hex[:8]}")
    user = User(
        id=uuid.uuid4(),
        email=f"{uuid.uuid4().hex[:8]}@example.com",
        display_name="Other User",
        token_version=1,
        is_active=True,
    )
    db.add_all([org, user])
    db.flush()
    queue = Queue(id=uuid.uuid4(), organization_id=org.id, name="Other queue")
    db.add_all([Membership(user_id=user.id, organization_id=org.id, role=Role.ADMIN), queue])
    db.flush()
    member = QueueMember(queue_id=queue.id, user_id=user.id)
    db.add(member)
    db.commit()
    queue_id, user_id, member_id = queue.id, user.id, member.id
    # A foreign row that stays in the session can hide a missing organization filter.
    db.expunge_all()

    response = await authed_client.delete(f"/queues/{queue_id}/members/{user_id}")

    assert response.status_code == 404, response.text
    assert db.query(QueueMember.id).filter(QueueMember.id == member_id).scalar() == member_id


@pytest.mark.asyncio
async def test_remove_queue_member_of_own_organization(authed_client, test_auth):
    queue = await authed_client.post("/queues", json={"name": f"Queue {uuid.uuid4().hex[:6]}"})
    members_url = f"/queues/{queue.json()['id']}/members"
    await authed_client.post(members_url, json={"user_id": str(test_auth.user.id)})

    removed = await authed_client.delete(f"{members_url}/{test_auth.user.id}")
    repeated = await authed_client.delete(f"{members_url}/{test_auth.user.id}")

    assert removed.status_code == 204, removed.text
    assert repeated.status_code == 404
    assert (await authed_client.get(members_url)).json() == []
