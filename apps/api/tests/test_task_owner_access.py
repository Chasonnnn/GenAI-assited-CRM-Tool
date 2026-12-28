"""Only the creator, the assigned user, or an administrator can change a task."""

import uuid

import pytest
from httpx import ASGITransport, AsyncClient

from app.core.csrf import CSRF_COOKIE_NAME, CSRF_HEADER, generate_csrf_token
from app.core.deps import COOKIE_NAME, get_db
from app.core.security import create_session_token
from app.db.enums import Role
from app.db.models import (
    EntityNote,
    Match,
    Membership,
    Organization,
    OrganizationPermissionPolicy,
    Task,
    User,
    UserPermissionOverride,
)
from app.main import app
from app.services import session_service
from tests.test_tasks_match_scope import _create_intended_parent, _create_surrogate


def _user(db, org_id, role):
    user = User(
        id=uuid.uuid4(),
        email=f"{uuid.uuid4().hex[:8]}@example.com",
        display_name="Colleague",
        token_version=1,
        is_active=True,
    )
    db.add(user)
    db.flush()
    db.add(Membership(user_id=user.id, organization_id=org_id, role=role))
    db.flush()
    return user


@pytest.fixture
async def sign_in(db, test_org):
    clients = []

    async def _sign_in(user, role):
        token = create_session_token(
            user_id=user.id,
            org_id=test_org.id,
            role=role.value,
            token_version=1,
            mfa_verified=True,
            mfa_required=True,
        )
        session_service.create_session(
            db=db, user_id=user.id, org_id=test_org.id, token=token, request=None
        )
        csrf = generate_csrf_token()
        client = AsyncClient(
            transport=ASGITransport(app=app),
            base_url="https://test",
            cookies={COOKIE_NAME: token, CSRF_COOKIE_NAME: csrf},
            headers={CSRF_HEADER: csrf},
        )
        clients.append(client)
        return client

    app.dependency_overrides[get_db] = lambda: db
    yield _sign_in
    for client in clients:
        await client.aclose()
    app.dependency_overrides.clear()


def _task(db, org_id, creator, owner):
    task = Task(
        organization_id=org_id,
        created_by_user_id=creator.id,
        owner_type="user",
        owner_id=owner.id,
        title="Original",
        task_type="other",
    )
    db.add(task)
    db.commit()
    return task


async def _change(client, task_id):
    """Return the result of every route that changes one task."""
    bulk = await client.post("/tasks/bulk-complete", json={"task_ids": [str(task_id)]})
    return {
        "update": (await client.patch(f"/tasks/{task_id}", json={"title": "Changed"})).status_code,
        "complete": (await client.post(f"/tasks/{task_id}/complete")).status_code,
        "uncomplete": (await client.post(f"/tasks/{task_id}/uncomplete")).status_code,
        "bulk": bulk.json()["completed"],
        "delete": (await client.delete(f"/tasks/{task_id}")).status_code,
    }


@pytest.mark.parametrize("role", [Role.INTAKE_SPECIALIST, Role.CASE_MANAGER])
async def test_colleague_cannot_change_a_task(db, test_org, test_user, sign_in, role):
    task_id = _task(db, test_org.id, test_user, test_user).id
    client = await sign_in(_user(db, test_org.id, role), role)

    assert await _change(client, task_id) == {
        "update": 403,
        "complete": 403,
        "uncomplete": 403,
        "bulk": 0,
        "delete": 403,
    }
    db.expire_all()
    assert db.get(Task, task_id).title == "Original"
    assert db.get(Task, task_id).is_completed is False


async def test_admin_can_change_the_task_of_another_user(db, test_org, test_user, sign_in):
    task_id = _task(db, test_org.id, test_user, test_user).id
    client = await sign_in(_user(db, test_org.id, Role.ADMIN), Role.ADMIN)

    assert await _change(client, task_id) == {
        "update": 200,
        "complete": 200,
        "uncomplete": 200,
        "bulk": 1,
        "delete": 204,
    }


async def test_creator_and_assignee_keep_their_access(db, test_org, test_user, sign_in):
    colleague = _user(db, test_org.id, Role.INTAKE_SPECIALIST)
    client = await sign_in(colleague, Role.INTAKE_SPECIALIST)
    assigned = _task(db, test_org.id, test_user, colleague).id
    created = _task(db, test_org.id, colleague, test_user).id

    for task_id in (assigned, created):
        response = await client.patch(f"/tasks/{task_id}", json={"title": "Changed"})
        assert response.status_code == 200, response.text


async def test_assignee_cannot_delete_the_task(db, test_org, test_user, sign_in):
    colleague = _user(db, test_org.id, Role.CASE_MANAGER)
    client = await sign_in(colleague, Role.CASE_MANAGER)
    task_id = _task(db, test_org.id, test_user, colleague).id

    assert (await client.delete(f"/tasks/{task_id}")).status_code == 403
    db.expire_all()
    assert db.get(Task, task_id) is not None


def _parent(db, org_id, owner):
    parent = _create_intended_parent(db, org_id)
    parent.owner_type, parent.owner_id = "user", owner.id
    db.commit()
    return parent.id


async def _bulk_create(client, **subject):
    return await client.post(
        "/ai/create-bulk-tasks",
        json={
            "request_id": str(uuid.uuid4()),
            "tasks": [{"title": "Call", "task_type": "other"}],
            **{key: str(value) for key, value in subject.items()},
        },
    )


async def test_bulk_creation_requires_the_intended_parent_permission(
    db, test_org, test_user, default_stage, sign_in
):
    colleague = _user(db, test_org.id, Role.INTAKE_SPECIALIST)
    parent_id = _parent(db, test_org.id, test_user)
    surrogate_id = _create_surrogate(db, test_org.id, colleague.id, default_stage).id
    db.commit()
    client = await sign_in(colleague, Role.INTAKE_SPECIALIST)

    alone = await _bulk_create(client, intended_parent_id=parent_id)
    both = await _bulk_create(client, intended_parent_id=parent_id, surrogate_id=surrogate_id)

    assert (alone.status_code, both.status_code) == (403, 403), (alone.text, both.text)
    assert db.query(Task).filter(Task.intended_parent_id == parent_id).count() == 0


async def test_bulk_creation_rejects_a_parent_of_another_organization(
    db, test_org, test_user, default_stage, sign_in
):
    other = Organization(id=uuid.uuid4(), name="Other", slug=f"other-{uuid.uuid4().hex[:8]}")
    db.add(other)
    db.flush()
    parent_id = _parent(db, other.id, test_user)
    surrogate_id = _create_surrogate(db, test_org.id, test_user.id, default_stage).id
    db.commit()
    client = await sign_in(_user(db, test_org.id, Role.ADMIN), Role.ADMIN)

    response = await _bulk_create(client, intended_parent_id=parent_id, surrogate_id=surrogate_id)

    assert response.status_code == 404, response.text
    assert db.query(Task).filter(Task.intended_parent_id == parent_id).count() == 0


async def test_bulk_creation_follows_the_intended_parent_scope(db, test_org, test_user, sign_in):
    colleague = _user(db, test_org.id, Role.INTAKE_SPECIALIST)
    db.add(OrganizationPermissionPolicy(organization_id=test_org.id, version=2))
    for permission in ("view_intended_parents", "create_tasks"):
        db.add(
            UserPermissionOverride(
                organization_id=test_org.id,
                user_id=colleague.id,
                permission=permission,
                override_type="grant",
            )
        )
    own = _parent(db, test_org.id, colleague)
    foreign = _parent(db, test_org.id, test_user)
    client = await sign_in(colleague, Role.INTAKE_SPECIALIST)

    allowed = await _bulk_create(client, intended_parent_id=own)
    denied = await _bulk_create(client, intended_parent_id=foreign)

    assert allowed.status_code == 200, allowed.text
    assert allowed.json()["success"] is True
    assert denied.status_code == 403
    assert "access to this intended_parent" in denied.json()["detail"]
    assert db.query(Task).filter(Task.intended_parent_id == own).count() == 1
    assert db.query(Task).filter(Task.intended_parent_id == foreign).count() == 0


@pytest.mark.parametrize("place", ["surrogate", "match"])
async def test_only_the_author_or_an_admin_deletes_a_note(
    db, test_org, test_user, default_stage, sign_in, place
):
    # Case managers work on surrogates from approval onward.
    default_stage.stage_key = default_stage.slug = "approved"
    default_stage.stage_type, default_stage.is_intake_stage = "post_approval", False
    surrogate = _create_surrogate(db, test_org.id, test_user.id, default_stage)
    match = Match(
        organization_id=test_org.id,
        match_number="M70003",
        surrogate_id=surrogate.id,
        intended_parent_id=_create_intended_parent(db, test_org.id).id,
        proposed_by_user_id=test_user.id,
        status="accepted",
    )
    db.add(match)
    db.commit()
    author = _user(db, test_org.id, Role.CASE_MANAGER)
    clients = {
        "author": await sign_in(author, Role.CASE_MANAGER),
        "colleague": await sign_in(_user(db, test_org.id, Role.CASE_MANAGER), Role.CASE_MANAGER),
        "admin": await sign_in(_user(db, test_org.id, Role.ADMIN), Role.ADMIN),
    }
    create, field = {
        "surrogate": (f"/surrogates/{surrogate.id}/notes", "body"),
        "match": (f"/matches/{match.id}/notes", "content"),
    }[place]

    async def add_note():
        response = await clients["author"].post(create, json={field: "Synthetic"})
        assert response.status_code == 201, response.text
        note_id = response.json()["id"]
        path = f"/notes/{note_id}" if place == "surrogate" else f"{create}/{note_id}"
        return uuid.UUID(note_id), path

    note_id, path = await add_note()
    denied = await clients["colleague"].delete(path)
    assert denied.status_code == 403
    assert denied.json()["detail"] == "Not authorized to delete this note"
    db.expire_all()
    assert db.get(EntityNote, note_id) is not None
    assert (await clients["author"].delete(path)).status_code == 204
    _, path = await add_note()
    assert (await clients["admin"].delete(path)).status_code == 204
