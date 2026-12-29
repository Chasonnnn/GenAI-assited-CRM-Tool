from __future__ import annotations

from datetime import UTC, date, datetime, time, timedelta
from types import SimpleNamespace
from uuid import UUID, uuid4

import httpx
import pytest
from sqlalchemy import event, update

from app.core.encryption import hash_email
from app.db.enums import OwnerType, TaskType
from app.db.models import Donor, Organization, Task
from app.services import (
    calendar_service,
    google_tasks_cleanup_service,
    google_tasks_sync_service,
    http_service,
    pipeline_service,
    task_service,
)


class _FakeResponse:
    def __init__(self, status_code: int, payload: dict | None = None, text: str = ""):
        self.status_code = status_code
        self._payload = payload or {}
        self.text = text
        self.content = b"1" if payload is not None else b""

    def json(self):
        return self._payload


class _AsyncClientFactory:
    def __init__(self, request_handler):
        self._handler = request_handler

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False

    async def request(self, method, url, headers=None, params=None, json=None):
        return await self._handler(
            method=method, url=url, headers=headers, params=params, json=json
        )

    async def get(self, url, headers=None, params=None):
        return await self._handler(method="GET", url=url, headers=headers, params=params, json=None)

    async def post(self, url, headers=None, params=None, json=None, timeout=None):
        del timeout
        return await self._handler(
            method="POST", url=url, headers=headers, params=params, json=json
        )

    async def put(self, url, headers=None, params=None, json=None):
        return await self._handler(method="PUT", url=url, headers=headers, params=params, json=json)

    async def delete(self, url, headers=None, params=None):
        return await self._handler(
            method="DELETE", url=url, headers=headers, params=params, json=None
        )


def _make_task(**overrides) -> Task:
    base = {
        "id": uuid4(),
        "organization_id": uuid4(),
        "created_by_user_id": uuid4(),
        "owner_type": OwnerType.USER.value,
        "owner_id": uuid4(),
        "title": "Task",
        "description": "desc",
        "task_type": TaskType.OTHER.value,
        "due_date": date(2026, 1, 2),
        "due_time": time(9, 30),
        "is_completed": False,
        "google_task_id": None,
        "google_task_list_id": None,
        "google_task_updated_at": None,
        "surrogate_id": None,
        "intended_parent_id": None,
        "workflow_execution_id": None,
    }
    base.update(overrides)
    return Task(**base)


def test_google_task_helper_conversions():
    naive = datetime(2026, 1, 2, 3, 4, 5)
    aware = datetime(2026, 1, 2, 3, 4, 5, tzinfo=UTC)

    assert google_tasks_sync_service._to_utc(None) is None
    assert google_tasks_sync_service._to_utc(naive).tzinfo == UTC
    assert google_tasks_sync_service._to_utc(aware) == aware
    assert google_tasks_sync_service._parse_google_datetime("2026-01-02T03:04:05Z") is not None
    assert google_tasks_sync_service._parse_google_datetime("bad-date") is None
    assert google_tasks_sync_service._to_google_datetime(aware).endswith("Z")
    assert google_tasks_sync_service._encode_google_id("a/b c") == "a%2Fb%20c"

    due_date, due_time = google_tasks_sync_service._google_due_to_task_fields(
        "2026-01-05T00:00:00Z"
    )
    assert due_date == date(2026, 1, 5)
    assert due_time is None

    due_date, due_time = google_tasks_sync_service._google_due_to_task_fields(
        "2026-01-05T09:45:00Z"
    )
    assert due_date == date(2026, 1, 5)
    assert due_time == time(9, 45)


def test_google_task_payload_and_sync_predicates():
    task = _make_task(is_completed=True, completed_at=datetime(2026, 1, 2, 10, 0, tzinfo=UTC))
    payload = google_tasks_sync_service._build_google_task_payload(task)
    assert payload["status"] == "completed"
    assert "due" in payload
    assert "completed" in payload

    assert google_tasks_sync_service._should_sync_task_to_google(task) is True
    workflow_task = _make_task(task_type=TaskType.WORKFLOW_APPROVAL.value)
    assert google_tasks_sync_service._should_sync_task_to_google(workflow_task) is False


@pytest.mark.asyncio
async def test_google_request_success_and_exception(monkeypatch):
    async def _handler(**kwargs):
        path = kwargs["url"]
        if path.endswith("/ok"):
            return _FakeResponse(200, {"items": []})
        raise RuntimeError("network")

    monkeypatch.setattr(
        google_tasks_sync_service.httpx,
        "AsyncClient",
        lambda timeout=30.0: _AsyncClientFactory(_handler),
    )

    code, payload = await google_tasks_sync_service._google_request(
        access_token="tok",
        method="GET",
        path="/ok",
    )
    assert code == 200
    assert payload == {"items": []}

    code, payload = await google_tasks_sync_service._google_request(
        access_token="tok",
        method="GET",
        path="/explode",
    )
    assert code == 0
    assert payload is None


@pytest.mark.asyncio
async def test_google_request_retries_transient_status_and_preserves_final_status(
    monkeypatch,
):
    async def _sleep(_delay):
        return None

    monkeypatch.setattr(http_service.asyncio, "sleep", _sleep)

    calls = {"count": 0}

    async def _handler(**kwargs):
        calls["count"] += 1
        if kwargs["url"].endswith("/retry") and calls["count"] == 1:
            return _FakeResponse(500, {"error": {"message": "temporary"}})
        return _FakeResponse(200, {"items": []})

    monkeypatch.setattr(
        google_tasks_sync_service.httpx,
        "AsyncClient",
        lambda timeout=30.0: _AsyncClientFactory(_handler),
    )

    code, payload = await google_tasks_sync_service._google_request(
        access_token="tok",
        method="GET",
        path="/retry",
    )

    assert calls["count"] == 2
    assert code == 200
    assert payload == {"items": []}

    final_calls = {"count": 0}

    async def _final_handler(**_kwargs):
        final_calls["count"] += 1
        return _FakeResponse(500, {"error": {"message": "still down"}})

    monkeypatch.setattr(
        google_tasks_sync_service.httpx,
        "AsyncClient",
        lambda timeout=30.0: _AsyncClientFactory(_final_handler),
    )

    code, payload = await google_tasks_sync_service._google_request(
        access_token="tok",
        method="GET",
        path="/retry",
    )

    assert final_calls["count"] == 3
    assert code == 500
    assert payload == {"error": {"message": "still down"}}


@pytest.mark.asyncio
async def test_google_request_does_not_retry_non_transient_status(monkeypatch):
    calls = {"count": 0}

    async def _handler(**_kwargs):
        calls["count"] += 1
        return _FakeResponse(403, {"error": {"message": "denied"}})

    monkeypatch.setattr(
        google_tasks_sync_service.httpx,
        "AsyncClient",
        lambda timeout=30.0: _AsyncClientFactory(_handler),
    )

    code, payload = await google_tasks_sync_service._google_request(
        access_token="tok",
        method="GET",
        path="/users/@me/lists",
    )

    assert calls["count"] == 1
    assert code == 403
    assert payload == {"error": {"message": "denied"}}


@pytest.mark.asyncio
async def test_google_list_helpers(monkeypatch):
    list_calls = {"lists": 0, "tasks": 0}

    async def _fake_request(*, access_token, method, path, params=None, json_body=None):
        del access_token, method, params, json_body
        if path == "/users/@me/lists":
            list_calls["lists"] += 1
            if list_calls["lists"] == 1:
                return 200, {"items": [{"id": "L1"}], "nextPageToken": "n"}
            return 200, {"items": [{"id": "L2"}]}
        if path.endswith("/tasks"):
            list_calls["tasks"] += 1
            if list_calls["tasks"] == 1:
                return 200, {"items": [{"id": "T1"}], "nextPageToken": "x"}
            return 200, {"items": [{"id": "T2"}]}
        return 500, None

    monkeypatch.setattr(google_tasks_sync_service, "_google_request", _fake_request)

    lists, list_error = await google_tasks_sync_service._list_google_task_lists("tok")
    assert list_error is None
    assert [item["id"] for item in lists] == ["L1", "L2"]

    tasks = await google_tasks_sync_service._list_google_tasks("tok", "L1")
    assert [item["id"] for item in tasks] == ["T1", "T2"]


@pytest.mark.asyncio
async def test_google_upsert_delete_and_access_paths(monkeypatch, db):
    task = _make_task(owner_id=uuid4(), google_task_id="remote-1", google_task_list_id="default")

    async def _token(*args, **kwargs):
        return "tok"

    calls: list[str] = []

    async def _fake_request(
        *, access_token, method, path, params=None, json_body=None, max_attempts=3
    ):
        del access_token, params, json_body, max_attempts
        calls.append(f"{method}:{path}")
        if method == "GET" and path == "/users/@me/lists/%40default":
            return 200, {"id": "default"}
        if method == "PATCH":
            return 404, None
        if method == "POST":
            return 201, {"id": "created-1", "updated": "2026-01-03T10:00:00Z"}
        if method == "DELETE":
            return 204, None
        return 200, {"items": []}

    monkeypatch.setattr(google_tasks_sync_service.oauth_service, "get_access_token_async", _token)
    monkeypatch.setattr(google_tasks_sync_service, "_google_request", _fake_request)

    upsert = await google_tasks_sync_service._upsert_google_task_for_platform_task(task, db)
    assert upsert is not None
    assert upsert[0] == "created-1"
    assert any(item.startswith("PATCH:") for item in calls)
    assert any(item.startswith("POST:") for item in calls)

    deleted = await google_tasks_sync_service._delete_google_task_for_platform_task(task, db)
    assert deleted is True

    monkeypatch.setattr(
        google_tasks_sync_service.oauth_service,
        "get_user_integration",
        lambda *_args, **_kwargs: SimpleNamespace(id=uuid4()),
    )

    def _run_probe_ok(coro, timeout=20):
        del timeout
        coro.close()
        return True, None

    monkeypatch.setattr(google_tasks_sync_service, "run_async", _run_probe_ok)
    ok, reason = google_tasks_sync_service.check_google_tasks_access(db, uuid4())
    assert ok is True
    assert reason is None

    def _run_probe_fail(coro, timeout=20):
        del timeout
        coro.close()
        raise RuntimeError("probe failed")

    monkeypatch.setattr(google_tasks_sync_service, "run_async", _run_probe_fail)
    ok, reason = google_tasks_sync_service.check_google_tasks_access(db, uuid4())
    assert ok is False
    assert reason == "probe_failed"


@pytest.mark.asyncio
async def test_uncertain_donor_post_reconciles_marker_without_replaying(monkeypatch, db):
    task = _make_task(donor_id=uuid4(), google_task_list_id=None)

    async def _token(*_args, **_kwargs):
        return "tok"

    task_snapshots = 0
    post_attempts: list[int] = []

    async def _fake_request(
        *, access_token, method, path, params=None, json_body=None, max_attempts=3
    ):
        nonlocal task_snapshots
        del access_token, params
        if path == "/users/@me/lists/%40default":
            return 200, {"id": "concrete-default-list"}
        if method == "GET" and path == "/lists/concrete-default-list/tasks":
            task_snapshots += 1
            if task_snapshots == 1:
                return 200, {"items": []}
            return 200, {
                "items": [
                    {
                        "id": "accepted-after-timeout",
                        "notes": (f"[Surrogacy Force task ID: {task.id}]"),
                        "updated": "2026-08-29T12:00:00Z",
                    }
                ]
            }
        if method == "POST":
            assert json_body is not None
            assert f"[Surrogacy Force task ID: {task.id}]" in str(json_body["notes"])
            post_attempts.append(max_attempts)
            return 0, None
        raise AssertionError(f"Unexpected Google request: {method} {path}")

    monkeypatch.setattr(google_tasks_sync_service.oauth_service, "get_access_token_async", _token)
    monkeypatch.setattr(google_tasks_sync_service, "_google_request", _fake_request)

    result = await google_tasks_sync_service._upsert_google_task_for_platform_task(task, db)

    assert result is not None
    assert result[0] == "accepted-after-timeout"
    assert result[1] == "concrete-default-list"
    assert post_attempts == [1]


@pytest.mark.asyncio
async def test_failed_donor_patch_is_not_mistaken_for_creation_reconciliation(
    monkeypatch,
    db,
):
    task = _make_task(
        donor_id=uuid4(),
        google_task_id="existing-remote",
        google_task_list_id="concrete-list",
    )

    async def _token(*_args, **_kwargs):
        return "tok"

    requests: list[tuple[str, str]] = []

    async def _fake_request(
        *, access_token, method, path, params=None, json_body=None, max_attempts=3
    ):
        del access_token, params, json_body, max_attempts
        requests.append((method, path))
        return 503, {"error": {"message": "temporarily unavailable"}}

    monkeypatch.setattr(google_tasks_sync_service.oauth_service, "get_access_token_async", _token)
    monkeypatch.setattr(google_tasks_sync_service, "_google_request", _fake_request)

    result = await google_tasks_sync_service._upsert_google_task_for_platform_task(task, db)

    assert result is None
    assert requests == [("PATCH", "/lists/concrete-list/tasks/existing-remote")]


def test_sync_platform_task_wrappers(monkeypatch, db):
    task = _make_task(owner_id=uuid4())
    task.google_task_updated_at = datetime(2026, 1, 1, tzinfo=UTC)

    monkeypatch.setattr(
        google_tasks_sync_service.oauth_service,
        "get_user_integration",
        lambda *_args, **_kwargs: SimpleNamespace(id=uuid4()),
    )

    def _run_async_success(coro, timeout=30):
        del timeout
        coro.close()
        return ("new-remote", "default", datetime(2026, 1, 2, tzinfo=UTC))

    monkeypatch.setattr(google_tasks_sync_service, "run_async", _run_async_success)
    google_tasks_sync_service.sync_platform_task_to_google(db, task)
    assert task.google_task_id == "new-remote"
    assert task.google_task_list_id == "default"

    task.google_task_id = "remote-1"

    def _run_async_fail(coro, timeout=30):
        del timeout
        coro.close()
        raise RuntimeError("sync fail")

    monkeypatch.setattr(google_tasks_sync_service, "run_async", _run_async_fail)
    google_tasks_sync_service.delete_platform_task_from_google(db, task)

    remote_newer = google_tasks_sync_service._is_google_task_newer(
        task, datetime(2026, 1, 3, tzinfo=UTC)
    )
    assert remote_newer is True


@pytest.mark.asyncio
async def test_sync_google_tasks_marks_scope_missing_after_403(db, test_auth, monkeypatch):
    from app.db.models import UserIntegration

    integration = UserIntegration(
        user_id=test_auth.user.id,
        integration_type="google_calendar",
        access_token_encrypted="token-1",
        refresh_token_encrypted="token-2",
        granted_scopes=None,
    )
    db.add(integration)
    db.commit()

    async def _token(*_args, **_kwargs):
        return "tok"

    async def _fake_request(*, access_token, method, path, params=None, json_body=None):
        del access_token, method, params, json_body
        if path == "/users/@me/lists":
            return 403, {"error": {"message": "Request had insufficient authentication scopes."}}
        return 500, None

    monkeypatch.setattr(google_tasks_sync_service.oauth_service, "get_access_token_async", _token)
    monkeypatch.setattr(google_tasks_sync_service, "_google_request", _fake_request)

    changed = await google_tasks_sync_service.sync_google_tasks_for_user_async(
        db,
        user_id=test_auth.user.id,
        org_id=test_auth.org.id,
    )
    assert changed == 0

    db.refresh(integration)
    assert integration.granted_scopes == []


@pytest.mark.asyncio
async def test_correlated_donor_tasks_are_locked_in_one_scoped_batch(db, test_auth, monkeypatch):
    def donor_task(*, org_id, owner_id, number, archived=False):
        pipeline = pipeline_service.get_or_create_default_pipeline(
            db, org_id, entity_type="egg_donor"
        )
        stage = pipeline_service.get_stage_by_key(db, pipeline.id, "new")
        assert stage is not None
        email = f"batch-{number.lower()}@example.com"
        donor = Donor(
            organization_id=org_id,
            donor_number=number,
            donor_type="egg",
            stage_id=stage.id,
            full_name=number,
            email=email,
            email_hash=hash_email(email),
            is_archived=archived,
        )
        task = Task(
            organization_id=org_id,
            created_by_user_id=test_auth.user.id,
            donor=donor,
            owner_type=OwnerType.USER.value,
            owner_id=owner_id,
            title=f"local-{number}",
            task_type=TaskType.OTHER.value,
        )
        db.add(task)
        db.flush()
        return task

    other_org = Organization(name="Other batch org", slug=f"other-batch-{uuid4().hex}")
    db.add(other_org)
    db.flush()
    valid = [
        donor_task(
            org_id=test_auth.org.id,
            owner_id=test_auth.user.id,
            number=number,
        )
        for number in ("D81001", "D81002")
    ]
    wrong_owner = donor_task(org_id=test_auth.org.id, owner_id=uuid4(), number="D81003")
    archived = donor_task(
        org_id=test_auth.org.id,
        owner_id=test_auth.user.id,
        number="D81004",
        archived=True,
    )
    cross_org = donor_task(org_id=other_org.id, owner_id=test_auth.user.id, number="D81005")
    blocked_exact = donor_task(org_id=test_auth.org.id, owner_id=test_auth.user.id, number="D81006")
    blocked_default = donor_task(
        org_id=test_auth.org.id, owner_id=test_auth.user.id, number="D81007"
    )
    malformed_remote = donor_task(
        org_id=test_auth.org.id, owner_id=test_auth.user.id, number="D81008"
    )
    db.commit()

    def remote(remote_id, task_id, title):
        return {
            "id": remote_id,
            "title": title,
            "notes": f"[Surrogacy Force task ID: {task_id}]",
            "updated": "2099-01-01T00:00:00Z",
        }

    remotes = [
        remote("remote-valid-1", valid[0].id, "valid-1"),
        remote("remote-valid-2", valid[1].id, "valid-2"),
        remote("remote-owner", wrong_owner.id, "wrong-owner"),
        remote("remote-archive", archived.id, "archived"),
        remote("remote-cross-org", cross_org.id, "cross-org"),
        remote("remote-blocked-exact", blocked_exact.id, "blocked-exact"),
        remote("remote-blocked-default", blocked_default.id, "blocked-default"),
        remote(42, malformed_remote.id, "malformed-remote-id"),
    ]
    monkeypatch.setattr(
        google_tasks_sync_service.oauth_service,
        "get_user_integration",
        lambda *_args: SimpleNamespace(granted_scopes=None),
    )

    async def token(*_args):
        return "token"

    async def lists(_token):
        return [{"id": "list-1"}], None

    async def tasks(_token, _list_id):
        return remotes

    monkeypatch.setattr(google_tasks_sync_service.oauth_service, "get_access_token_async", token)
    monkeypatch.setattr(google_tasks_sync_service, "_list_google_task_lists", lists)
    monkeypatch.setattr(google_tasks_sync_service, "_list_google_tasks", tasks)
    monkeypatch.setattr(task_service, "user_can_view_donors", lambda *_args: True)
    monkeypatch.setattr(
        google_tasks_cleanup_service,
        "list_tombstoned_remote_keys",
        lambda *_args, **_kwargs: {
            ("list-1", "remote-blocked-exact"),
            ("@default", "remote-blocked-default"),
        },
    )

    lock_queries = []

    def capture_lock_query(_conn, _cursor, statement, parameters, _context, _many):
        if "FROM tasks JOIN donors" in statement and "FOR UPDATE" in statement:
            lock_queries.append((statement, parameters))

    event.listen(db.get_bind(), "before_cursor_execute", capture_lock_query)
    try:
        changed = await google_tasks_sync_service._sync_google_tasks_for_user_async(
            db, user_id=test_auth.user.id, org_id=test_auth.org.id
        )
    finally:
        event.remove(db.get_bind(), "before_cursor_execute", capture_lock_query)

    assert changed == 2
    assert len(lock_queries) == 1
    assert "ORDER BY tasks.id FOR UPDATE OF tasks" in lock_queries[0][0]
    locked_parameters = set(lock_queries[0][1].values())
    assert blocked_exact.id not in locked_parameters
    assert blocked_default.id not in locked_parameters
    assert malformed_remote.id not in locked_parameters
    assert [task.title for task in valid] == ["valid-1", "valid-2"]
    assert wrong_owner.title == "local-D81003"
    assert archived.title == "local-D81004"
    assert cross_org.title == "local-D81005"
    assert blocked_exact.title == "local-D81006"
    assert blocked_default.title == "local-D81007"
    assert malformed_remote.title == "local-D81008"


@pytest.fixture
def google_tasks_api(db, test_auth, monkeypatch):
    """One Google list that keeps deleted entries, as the provider does."""
    remotes: list[dict] = []
    calls: list[str] = []

    async def token(*_args):
        return "token"

    async def request(*, method, path, json_body=None, **_kwargs):
        calls.append(method)
        if path == "/users/@me/lists":
            return 200, {"items": [{"id": "list-1"}]}
        if path.startswith("/users/@me/lists/"):
            return 200, {"id": "list-1"}
        if method == "GET":
            return 200, {"items": [dict(item) for item in remotes]}
        assert method == "POST", f"unexpected request {method} {path}"
        created = {
            **json_body,
            "id": f"remote-created-{len(remotes)}",
            "updated": "2099-01-02T00:00:00Z",
        }
        remotes.append(created)
        return 200, created

    monkeypatch.setattr(
        google_tasks_sync_service.oauth_service,
        "get_user_integration",
        lambda *_args: SimpleNamespace(granted_scopes=None),
    )
    monkeypatch.setattr(google_tasks_sync_service.oauth_service, "get_access_token_async", token)
    monkeypatch.setattr(google_tasks_sync_service, "_google_request", request)

    async def sync():
        calls.clear()
        return await google_tasks_sync_service._sync_google_tasks_for_user_async(
            db, user_id=test_auth.user.id, org_id=test_auth.org.id
        )

    return SimpleNamespace(remotes=remotes, calls=calls, sync=sync)


def _synced_task(test_auth, **overrides) -> Task:
    return _make_task(
        organization_id=test_auth.org.id,
        created_by_user_id=test_auth.user.id,
        owner_id=test_auth.user.id,
        google_task_id="remote-1",
        google_task_list_id="list-1",
        google_task_updated_at=datetime(2026, 1, 1, tzinfo=UTC),
        **overrides,
    )


@pytest.mark.asyncio
async def test_duplicate_is_unlinked_and_stays_local(db, test_auth, google_tasks_api):
    winner = _synced_task(test_auth)
    duplicate = _synced_task(test_auth, title="Local copy")
    duplicate.google_task_list_id = google_tasks_sync_service.GOOGLE_DEFAULT_TASKLIST_ID
    db.add_all([winner, duplicate])
    db.commit()
    duplicate_id = duplicate.id
    google_tasks_api.remotes.append({"id": "remote-1", "title": winner.title})

    for _ in range(3):
        await google_tasks_api.sync()
        assert set(google_tasks_api.calls) == {"GET"}
        db.expire_all()
        assert winner.google_task_id == "remote-1"
        kept = db.get(Task, duplicate_id)
        assert kept is not None and kept.title == "Local copy"
        assert kept.google_task_id is None
        assert kept.google_task_list_id is None
        assert kept.google_task_updated_at is None


@pytest.mark.asyncio
async def test_task_without_linked_record_survives_google_deletion(db, test_auth, google_tasks_api):
    task = _synced_task(test_auth, title="Call the clinic")
    db.add(task)
    db.commit()
    task_id = task.id
    google_tasks_api.remotes.append(
        {"id": "remote-1", "deleted": True, "updated": "2099-01-01T00:00:00Z"}
    )

    assert await google_tasks_api.sync() == 1
    db.expire_all()

    kept = db.get(Task, task_id)
    assert kept is not None
    assert (kept.title, kept.description) == ("Call the clinic", "desc")
    assert kept.is_completed is False
    assert kept.google_task_id is None
    assert kept.google_task_list_id is None
    assert kept.google_task_updated_at is None

    # Google keeps returning the deleted entry: later syncs change and send nothing.
    for _ in range(2):
        assert await google_tasks_api.sync() == 0
        assert set(google_tasks_api.calls) == {"GET"}
    assert db.query(Task).filter(Task.organization_id == test_auth.org.id).count() == 1


@pytest.mark.asyncio
async def test_edit_after_google_deletion_creates_one_google_copy(
    authed_client, db, test_auth, google_tasks_api
):
    task = _synced_task(test_auth)
    db.add(task)
    db.commit()
    google_tasks_api.remotes.append(
        {"id": "remote-1", "deleted": True, "updated": "2099-01-01T00:00:00Z"}
    )
    await google_tasks_api.sync()

    google_tasks_api.calls.clear()
    response = await authed_client.patch(f"/tasks/{task.id}", json={"title": "Edited"})
    assert response.status_code == 200, response.text
    assert google_tasks_api.calls.count("POST") == 1
    db.expire_all()
    assert task.google_task_id == "remote-created-1"
    assert google_tasks_api.remotes[1]["title"] == "Edited"

    for _ in range(2):
        assert await google_tasks_api.sync() == 0
        assert set(google_tasks_api.calls) == {"GET"}
    assert task.google_task_id == "remote-created-1"
    assert len(google_tasks_api.remotes) == 2
    assert db.query(Task).filter(Task.organization_id == test_auth.org.id).count() == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("live_first", [False, True])
async def test_copy_created_during_the_sync_stays_linked_to_its_task(
    db, test_auth, google_tasks_api, monkeypatch, live_first
):
    task = _synced_task(test_auth)
    db.add(task)
    db.commit()

    async def list_tasks(_token, _list_id):
        # A staff edit stores a new Google copy after the sync has read the task.
        db.execute(
            update(Task)
            .where(Task.id == task.id)
            .values(google_task_id="remote-2")
            .execution_options(synchronize_session=False)
        )
        entries = [
            {"id": "remote-1", "deleted": True, "updated": "2099-01-01T00:00:00Z"},
            {"id": "remote-2", "title": "Task", "updated": "2026-01-01T00:00:00Z"},
        ]
        return entries[::-1] if live_first else entries

    monkeypatch.setattr(google_tasks_sync_service, "_list_google_tasks", list_tasks)

    for _ in range(2):
        assert await google_tasks_api.sync() == 0
        db.expire_all()
        tasks = db.query(Task).filter(Task.organization_id == test_auth.org.id).all()
        assert [item.id for item in tasks] == [task.id]
        assert task.google_task_id == "remote-2"
        assert task.google_task_list_id == "list-1"


@pytest.mark.asyncio
@pytest.mark.parametrize("foreign", ["organization", "owner"])
async def test_sync_does_not_match_a_copy_linked_outside_its_scope(
    db, test_auth, google_tasks_api, foreign
):
    other_org = Organization(name="Other sync org", slug=f"other-sync-{uuid4().hex}")
    db.add(other_org)
    db.flush()
    scope = (
        {"organization_id": other_org.id} if foreign == "organization" else {"owner_id": uuid4()}
    )
    outside = _synced_task(test_auth, title="Outside")
    for name, value in scope.items():
        setattr(outside, name, value)
    db.add(outside)
    db.commit()
    google_tasks_api.remotes.append(
        {"id": "remote-1", "title": "Remote title", "updated": "2099-01-01T00:00:00Z"}
    )

    assert await google_tasks_api.sync() == 1
    db.expire_all()
    assert (outside.title, outside.google_task_id) == ("Outside", "remote-1")
    imported = (
        db.query(Task)
        .filter(Task.organization_id == test_auth.org.id, Task.owner_id == test_auth.user.id)
        .one()
    )
    assert imported.title == "Remote title"


@pytest.mark.asyncio
async def test_unlinked_donor_task_is_not_changed_again_by_the_same_deletion(
    db, test_auth, google_tasks_api
):
    pipeline = pipeline_service.get_or_create_default_pipeline(
        db, test_auth.org.id, entity_type="egg_donor"
    )
    stage = pipeline_service.get_stage_by_key(db, pipeline.id, "new")
    assert stage is not None
    email = "unlinked-donor@example.com"
    donor = Donor(
        organization_id=test_auth.org.id,
        donor_number="D81010",
        donor_type="egg",
        stage_id=stage.id,
        full_name="D81010",
        email=email,
        email_hash=hash_email(email),
    )
    task = _synced_task(test_auth, donor=donor)
    db.add(task)
    db.commit()
    google_tasks_api.remotes.append(
        {
            "id": "remote-1",
            "deleted": True,
            "notes": f"[Surrogacy Force task ID: {task.id}]",
            "updated": "2099-01-01T00:00:00Z",
        }
    )

    assert await google_tasks_api.sync() == 1
    assert task.google_task_id is None
    assert await google_tasks_api.sync() == 0


@pytest.mark.asyncio
async def test_task_api_disables_outbound_google_sync_after_scope_403(
    authed_client,
    db,
    test_auth,
    monkeypatch,
):
    from app.db.models import UserIntegration

    integration = UserIntegration(
        user_id=test_auth.user.id,
        integration_type="google_calendar",
        access_token_encrypted="token-1",
        refresh_token_encrypted="token-2",
        granted_scopes=None,
    )
    db.add(integration)
    db.commit()

    async def _token(*_args, **_kwargs):
        return "tok"

    google_requests = []

    async def _fake_request(
        *, access_token, method, path, params=None, json_body=None, max_attempts=3
    ):
        del access_token, params, json_body, max_attempts
        google_requests.append((method, path))
        return 403, {"error": {"message": "Request had insufficient authentication scopes."}}

    monkeypatch.setattr(google_tasks_sync_service.oauth_service, "get_access_token_async", _token)
    monkeypatch.setattr(google_tasks_sync_service, "_google_request", _fake_request)

    created = await authed_client.post("/tasks", json={"title": "Scope recovery task"})
    assert created.status_code == 201, created.text
    task_id = created.json()["id"]

    db.refresh(integration)
    assert integration.granted_scopes == []

    updated = await authed_client.patch(
        f"/tasks/{task_id}",
        json={"title": "Scope recovery task updated"},
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["title"] == "Scope recovery task updated"

    task = db.get(Task, UUID(task_id))
    assert task is not None
    task.google_task_id = "stale-remote-task"
    task.google_task_list_id = google_tasks_sync_service.GOOGLE_DEFAULT_TASKLIST_ID
    db.commit()

    deleted = await authed_client.delete(f"/tasks/{task_id}")
    assert deleted.status_code == 204, deleted.text
    assert google_requests == [("GET", "/users/@me/lists/%40default")]


def test_calendar_watch_helper_functions(monkeypatch):
    monkeypatch.setattr(calendar_service.settings, "API_BASE_URL", "https://api.example.com")
    assert calendar_service._calendar_events_endpoint("primary").endswith(
        "/calendars/primary/events"
    )
    assert "/events/" in calendar_service._calendar_event_endpoint("primary", "evt 1")
    assert calendar_service._channel_stop_endpoint().endswith("/channels/stop")
    assert (
        calendar_service._google_calendar_webhook_address()
        == "https://api.example.com/webhooks/google-calendar"
    )

    exp = calendar_service._parse_google_watch_expiration("1735689600000")
    assert exp is not None
    assert calendar_service._parse_google_watch_expiration("bad") is None
    assert calendar_service._watch_is_fresh(
        datetime.now(UTC) + timedelta(days=1), renew_before=timedelta(hours=1)
    )
    assert calendar_service._watch_is_fresh(None, renew_before=timedelta(hours=1)) is False


def test_calendar_verify_watch_token(monkeypatch):
    monkeypatch.setattr(
        calendar_service.oauth_service, "decrypt_token", lambda value: f"plain:{value}"
    )
    monkeypatch.setattr(
        calendar_service, "verify_secret", lambda provided, expected: provided == expected
    )
    assert calendar_service.verify_watch_channel_token("enc", "plain:enc") is True
    assert calendar_service.verify_watch_channel_token("enc", "wrong") is False
    assert calendar_service.verify_watch_channel_token(None, "x") is False


@pytest.mark.asyncio
async def test_get_google_events_retries_timeout_then_success(monkeypatch):
    async def _sleep(_delay):
        return None

    monkeypatch.setattr(http_service.asyncio, "sleep", _sleep)

    calls = {"count": 0}
    request = httpx.Request("GET", "https://calendar.example/events")

    async def _handler(**_kwargs):
        calls["count"] += 1
        if calls["count"] == 1:
            raise httpx.ReadTimeout("temporary", request=request)
        return _FakeResponse(
            200,
            {
                "items": [
                    {
                        "id": "evt-1",
                        "summary": "Retry Event",
                        "start": {"dateTime": "2026-02-19T18:30:00Z"},
                        "end": {"dateTime": "2026-02-19T19:30:00Z"},
                        "htmlLink": "https://calendar.google.com/event?eid=evt-1",
                    }
                ]
            },
        )

    monkeypatch.setattr(
        calendar_service.httpx,
        "AsyncClient",
        lambda timeout=30.0: _AsyncClientFactory(_handler),
    )

    events = await calendar_service.get_google_events(
        access_token="token",
        calendar_id="primary",
        time_min=datetime(2026, 2, 1, tzinfo=UTC),
        time_max=datetime(2026, 2, 2, tzinfo=UTC),
    )

    assert calls["count"] == 2
    assert len(events) == 1
    assert events[0]["summary"] == "Retry Event"


@pytest.mark.asyncio
async def test_list_google_calendar_ids_retries_timeout_then_success(monkeypatch):
    async def _sleep(_delay):
        return None

    monkeypatch.setattr(http_service.asyncio, "sleep", _sleep)

    calls = {"count": 0}
    request = httpx.Request("GET", "https://www.googleapis.com/calendar/v3/users/me/calendarList")

    async def _handler(**_kwargs):
        calls["count"] += 1
        if calls["count"] == 1:
            raise httpx.ReadTimeout("temporary", request=request)
        return _FakeResponse(200, {"items": [{"id": "team"}]})

    monkeypatch.setattr(
        calendar_service.httpx,
        "AsyncClient",
        lambda *args, **kwargs: _AsyncClientFactory(_handler),
    )

    calendar_ids = await calendar_service.list_google_calendar_ids("token")

    assert calls["count"] == 2
    assert calendar_ids == ["primary", "team"]


@pytest.mark.asyncio
async def test_list_google_calendar_ids_raises_after_retry_exhaustion(monkeypatch):
    async def _sleep(_delay):
        return None

    monkeypatch.setattr(http_service.asyncio, "sleep", _sleep)

    calls = {"count": 0}
    request = httpx.Request("GET", "https://www.googleapis.com/calendar/v3/users/me/calendarList")

    async def _handler(**_kwargs):
        calls["count"] += 1
        raise httpx.ReadTimeout("still down", request=request)

    monkeypatch.setattr(
        calendar_service.httpx,
        "AsyncClient",
        lambda *args, **kwargs: _AsyncClientFactory(_handler),
    )

    with pytest.raises(httpx.ReadTimeout):
        await calendar_service.list_google_calendar_ids("token")

    assert calls["count"] == 3


@pytest.mark.asyncio
async def test_list_google_calendar_ids_raises_after_transient_status_exhaustion(monkeypatch):
    async def _sleep(_delay):
        return None

    monkeypatch.setattr(http_service.asyncio, "sleep", _sleep)

    calls = {"count": 0}

    async def _handler(**_kwargs):
        calls["count"] += 1
        return _FakeResponse(503, {"error": {"message": "still down"}})

    monkeypatch.setattr(
        calendar_service.httpx,
        "AsyncClient",
        lambda *args, **kwargs: _AsyncClientFactory(_handler),
    )

    with pytest.raises(RuntimeError, match="calendar discovery"):
        await calendar_service.list_google_calendar_ids("token")

    assert calls["count"] == 3


@pytest.mark.asyncio
async def test_get_google_events_returns_empty_after_retry_exhaustion(monkeypatch, caplog):
    async def _sleep(_delay):
        return None

    monkeypatch.setattr(http_service.asyncio, "sleep", _sleep)

    calls = {"count": 0}
    request = httpx.Request("GET", "https://calendar.example/events")

    async def _handler(**_kwargs):
        calls["count"] += 1
        raise httpx.ReadTimeout("still down", request=request)

    monkeypatch.setattr(
        calendar_service.httpx,
        "AsyncClient",
        lambda timeout=30.0: _AsyncClientFactory(_handler),
    )

    events = await calendar_service.get_google_events(
        access_token="token",
        calendar_id="person@example.com",
        time_min=datetime(2026, 2, 1, tzinfo=UTC),
        time_max=datetime(2026, 2, 2, tzinfo=UTC),
    )

    assert calls["count"] == 3
    assert events == []
    calendar_records = [
        record for record in caplog.records if record.name == "app.services.calendar_service"
    ]
    assert (
        calendar_records[-1].message == "Google Calendar events fetch failed error_type=ReadTimeout"
    )
    assert "person@example.com" not in calendar_records[-1].message


@pytest.mark.asyncio
async def test_get_user_calendar_events_marks_retry_exhaustion_incomplete(monkeypatch):
    async def _sleep(_delay):
        return None

    monkeypatch.setattr(http_service.asyncio, "sleep", _sleep)
    monkeypatch.setattr(
        calendar_service.oauth_service,
        "get_user_integration",
        lambda *_args, **_kwargs: SimpleNamespace(id=uuid4()),
    )

    async def _token(*_args, **_kwargs):
        return "token"

    monkeypatch.setattr(calendar_service, "get_google_access_token", _token)

    calls = {"count": 0}
    request = httpx.Request("GET", "https://calendar.example/events")

    async def _handler(**_kwargs):
        calls["count"] += 1
        raise httpx.ReadTimeout("still down", request=request)

    monkeypatch.setattr(
        calendar_service.httpx,
        "AsyncClient",
        lambda timeout=30.0: _AsyncClientFactory(_handler),
    )

    result = await calendar_service.get_user_calendar_events(
        db=SimpleNamespace(),
        user_id=uuid4(),
        time_min=datetime(2026, 2, 1, tzinfo=UTC),
        time_max=datetime(2026, 2, 2, tzinfo=UTC),
    )

    assert calls["count"] == 3
    assert result == {
        "connected": True,
        "events": [],
        "error": "incomplete",
        "complete": False,
    }


@pytest.mark.asyncio
async def test_google_event_snapshot_marks_later_page_failure_incomplete(monkeypatch):
    async def _sleep(_delay):
        return None

    monkeypatch.setattr(http_service.asyncio, "sleep", _sleep)

    calls = {"count": 0}
    request = httpx.Request("GET", "https://calendar.example/events")

    async def _handler(**_kwargs):
        calls["count"] += 1
        if calls["count"] == 1:
            return _FakeResponse(
                200,
                {
                    "items": [
                        {
                            "id": "evt-page-1",
                            "summary": "First page",
                            "start": {"dateTime": "2026-02-19T18:30:00Z"},
                            "end": {"dateTime": "2026-02-19T19:30:00Z"},
                        }
                    ],
                    "nextPageToken": "page-2",
                },
            )
        raise httpx.ReadTimeout("page two unavailable", request=request)

    monkeypatch.setattr(
        calendar_service.httpx,
        "AsyncClient",
        lambda timeout=30.0: _AsyncClientFactory(_handler),
    )

    snapshot = await calendar_service._fetch_google_events_snapshot(
        access_token="token",
        calendar_id="primary",
        time_min=datetime(2026, 2, 1, tzinfo=UTC),
        time_max=datetime(2026, 2, 2, tzinfo=UTC),
    )

    assert calls["count"] == 4
    assert [event["id"] for event in snapshot["events"]] == ["evt-page-1"]
    assert snapshot["complete"] is False


@pytest.mark.asyncio
async def test_google_event_snapshot_marks_result_cap_incomplete(monkeypatch):
    async def _handler(**_kwargs):
        return _FakeResponse(
            200,
            {
                "items": [
                    {
                        "id": "evt-cap",
                        "summary": "At cap",
                        "start": {"dateTime": "2026-02-19T18:30:00Z"},
                        "end": {"dateTime": "2026-02-19T19:30:00Z"},
                    }
                ],
                "nextPageToken": "more-results",
            },
        )

    monkeypatch.setattr(
        calendar_service.httpx,
        "AsyncClient",
        lambda timeout=30.0: _AsyncClientFactory(_handler),
    )

    snapshot = await calendar_service._fetch_google_events_snapshot(
        access_token="token",
        calendar_id="primary",
        time_min=datetime(2026, 2, 1, tzinfo=UTC),
        time_max=datetime(2026, 2, 2, tzinfo=UTC),
        max_total_results=1,
    )

    assert [event["id"] for event in snapshot["events"]] == ["evt-cap"]
    assert snapshot["complete"] is False


@pytest.mark.asyncio
async def test_calendar_watch_http_paths(monkeypatch):
    async def _handler(**kwargs):
        if kwargs["url"].endswith("/watch"):
            return _FakeResponse(
                200,
                {"resourceId": "resource-1", "expiration": "1735689600000"},
            )
        return _FakeResponse(204, {})

    monkeypatch.setattr(calendar_service.settings, "API_BASE_URL", "https://api.example.com")
    monkeypatch.setattr(
        calendar_service.httpx,
        "AsyncClient",
        lambda *args, **kwargs: _AsyncClientFactory(_handler),
    )

    watch = await calendar_service._post_google_events_watch(
        access_token="tok",
        calendar_id="primary",
        channel_id="chan-1",
        channel_token="token",
        ttl_seconds=30,
    )
    assert watch is not None
    assert watch["resource_id"] == "resource-1"

    stopped = await calendar_service._post_google_channel_stop(
        access_token="tok",
        channel_id="chan-1",
        resource_id="resource-1",
    )
    assert stopped is True


@pytest.mark.asyncio
async def test_calendar_watch_stateful_flows(monkeypatch, db):
    user_id = uuid4()
    integration = SimpleNamespace(
        google_calendar_channel_id="old-channel",
        google_calendar_resource_id="old-resource",
        google_calendar_channel_token_encrypted="enc-token",
        google_calendar_watch_expires_at=datetime.now(UTC) + timedelta(hours=12),
        updated_at=None,
    )
    monkeypatch.setattr(
        calendar_service.oauth_service,
        "get_user_integration",
        lambda *_args, **_kwargs: integration,
    )

    async def _token(*_args, **_kwargs):
        return "tok"

    monkeypatch.setattr(calendar_service, "get_google_access_token", _token)

    async def _stop_channel(**kwargs):
        return True

    monkeypatch.setattr(calendar_service, "_post_google_channel_stop", _stop_channel)
    monkeypatch.setattr(
        calendar_service.oauth_service, "encrypt_token", lambda value: f"enc:{value}"
    )

    renewed = await calendar_service.ensure_google_calendar_watch(
        db=db,
        user_id=user_id,
        renew_before=timedelta(hours=1),
    )
    # Fresh watch metadata should skip renewal with a short renew window.
    assert renewed is False

    async def _start_watch(**kwargs):
        return {
            "channel_id": "new",
            "resource_id": "res",
            "expires_at": datetime.now(UTC) + timedelta(days=1),
        }

    monkeypatch.setattr(calendar_service, "_post_google_events_watch", _start_watch)
    renewed = await calendar_service.ensure_google_calendar_watch(
        db=db,
        user_id=user_id,
        renew_before=timedelta(days=100),
    )
    assert renewed is True
    assert integration.google_calendar_channel_id == "new"

    stopped = await calendar_service.stop_google_calendar_watch(db, user_id)
    assert stopped is True
    assert integration.google_calendar_channel_id is None


@pytest.mark.asyncio
async def test_calendar_event_crud_and_meet(monkeypatch):
    start = datetime(2026, 1, 2, 9, 0, tzinfo=UTC)
    end = datetime(2026, 1, 2, 10, 0, tzinfo=UTC)
    state = {"stored_event": None}

    async def _handler(**kwargs):
        method = kwargs["method"]
        url = kwargs["url"]
        if method == "POST" and url.endswith("/events"):
            if kwargs.get("params", {}).get("conferenceDataVersion") == "1":
                return _FakeResponse(
                    201,
                    {
                        "id": "meet-1",
                        "conferenceData": {
                            "entryPoints": [
                                {"entryPointType": "video", "uri": "https://meet.google.com/abc"}
                            ]
                        },
                    },
                )
            payload = {
                "id": "evt-1",
                "summary": kwargs["json"]["summary"],
                "start": {"dateTime": kwargs["json"]["start"]["dateTime"]},
                "end": {"dateTime": kwargs["json"]["end"]["dateTime"]},
                "htmlLink": "https://calendar/event",
            }
            state["stored_event"] = payload
            return _FakeResponse(201, payload)
        if method == "GET":
            return _FakeResponse(200, state["stored_event"])
        if method == "PUT":
            body = kwargs["json"]
            payload = {
                "id": "evt-1",
                "summary": body.get("summary", "Updated"),
                "start": {"dateTime": body["start"]["dateTime"]},
                "end": {"dateTime": body["end"]["dateTime"]},
                "htmlLink": "https://calendar/event-updated",
            }
            state["stored_event"] = payload
            return _FakeResponse(200, payload)
        if method == "DELETE":
            return _FakeResponse(204, {})
        return _FakeResponse(500, {})

    monkeypatch.setattr(
        calendar_service.httpx,
        "AsyncClient",
        lambda *args, **kwargs: _AsyncClientFactory(_handler),
    )

    created = await calendar_service.create_google_event(
        access_token="tok",
        calendar_id="primary",
        summary="Check-in",
        start_time=start,
        end_time=end,
        attendee_emails=["client@example.com"],
    )
    assert created is not None
    assert created["id"] == "evt-1"

    updated = await calendar_service.update_google_event(
        access_token="tok",
        calendar_id="primary",
        event_id="evt-1",
        summary="Updated Check-in",
        start_time=start + timedelta(hours=1),
        end_time=end + timedelta(hours=1),
    )
    assert updated is not None
    assert updated["summary"] == "Updated Check-in"

    deleted = await calendar_service.delete_google_event(
        access_token="tok",
        calendar_id="primary",
        event_id="evt-1",
    )
    assert deleted is True

    meet = await calendar_service.create_google_meet_link(
        access_token="tok",
        calendar_id="primary",
        summary="Meet",
        start_time=start,
        end_time=end,
        attendee_emails=["client@example.com"],
    )
    assert meet["event_id"] == "meet-1"
    assert meet["meet_url"].startswith("https://meet.google.com/")
