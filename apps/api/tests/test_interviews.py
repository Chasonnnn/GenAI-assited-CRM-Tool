"""
Tests for interview endpoints and background transcription.
"""

import threading
from datetime import UTC, datetime
from uuid import uuid4

import pytest
from httpx import AsyncClient
from sqlalchemy import event as sqlalchemy_event

from app.db.models import (
    AISettings,
    Attachment,
    InterviewAttachment,
    InterviewNote,
    Organization,
    Surrogate,
)
from app.schemas.interview import InterviewCreate, InterviewNoteCreate
from app.services import (
    ai_settings_service,
    interview_note_service,
    interview_service,
    transcription_service,
)
from app.services.ai_provider import ChatResponse


@pytest.fixture
def test_surrogate(db, test_org, test_user, default_stage):
    surrogate = Surrogate(
        id=uuid4(),
        surrogate_number=f"S{uuid4().int % 90000 + 10000:05d}",
        organization_id=test_org.id,
        stage_id=default_stage.id,
        status_label="new_unread",
        source="manual",
        owner_type="user",
        owner_id=test_user.id,
        full_name="Test Candidate",
        email="candidate@test.com",
        email_hash=uuid4().hex,
    )
    db.add(surrogate)
    db.flush()
    return surrogate


def _default_transcript_json():
    return {
        "type": "doc",
        "content": [
            {"type": "paragraph", "content": [{"type": "text", "text": "Transcript"}]},
        ],
    }


_DEFAULT_TRANSCRIPT = object()


def _create_interview(db, org_id, surrogate_id, user_id, transcript_json=_DEFAULT_TRANSCRIPT):
    if transcript_json is _DEFAULT_TRANSCRIPT:
        transcript_json = _default_transcript_json()

    data = InterviewCreate(
        interview_type="phone",
        conducted_at=datetime.now(UTC),
        duration_minutes=30,
        transcript_json=transcript_json,
        status="completed",
    )
    interview = interview_service.create_interview(
        db=db,
        org_id=org_id,
        surrogate_id=surrogate_id,
        user_id=user_id,
        data=data,
    )
    db.flush()
    return interview


@pytest.mark.asyncio
async def test_list_interviews_includes_counts(
    authed_client: AsyncClient, db, test_org, test_user, test_surrogate
):
    interview = _create_interview(db, test_org.id, test_surrogate.id, test_user.id)

    note = interview_note_service.create_note(
        db=db,
        org_id=test_org.id,
        interview=interview,
        user_id=test_user.id,
        data=InterviewNoteCreate(content="<p>Note</p>"),
    )
    db.add(note)

    attachment = Attachment(
        id=uuid4(),
        organization_id=test_org.id,
        surrogate_id=test_surrogate.id,
        uploaded_by_user_id=test_user.id,
        filename="audio.mp3",
        storage_key=f"{test_org.id}/{test_surrogate.id}/audio.mp3",
        content_type="audio/mpeg",
        file_size=1234,
        checksum_sha256=uuid4().hex * 2,
        scan_status="clean",
        quarantined=False,
    )
    db.add(attachment)
    db.flush()

    link = InterviewAttachment(
        id=uuid4(),
        interview_id=interview.id,
        attachment_id=attachment.id,
        organization_id=test_org.id,
    )
    db.add(link)
    db.flush()

    response = await authed_client.get(f"/surrogates/{test_surrogate.id}/interviews")
    assert response.status_code == 200

    data = response.json()
    assert len(data) == 1
    item = data[0]
    assert item["notes_count"] == 1
    assert item["attachments_count"] == 1
    assert item["has_transcript"] is True
    assert item["transcript_version"] == 1


@pytest.mark.asyncio
async def test_request_transcription_enqueues_job(
    authed_client: AsyncClient, db, test_org, test_user, test_surrogate, monkeypatch
):
    settings = AISettings(
        organization_id=test_org.id,
        is_enabled=True,
        provider="gemini",
        model="gemini-3.8-flash",
        current_version=1,
        consent_accepted_at=datetime.now(UTC),
        consent_accepted_by=test_user.id,
        api_key_encrypted=ai_settings_service.encrypt_api_key("sk-test"),
    )
    db.add(settings)
    db.flush()

    download_threads: list[int] = []

    def _fake_download(*_args, **_kwargs):
        download_threads.append(threading.get_ident())
        return b"audio"

    monkeypatch.setattr(transcription_service, "_download_file", _fake_download)

    async def _fake_transcribe_audio(*_args, **_kwargs):
        return "Transcript"

    monkeypatch.setattr(transcription_service, "transcribe_audio", _fake_transcribe_audio)
    interview = _create_interview(
        db, test_org.id, test_surrogate.id, test_user.id, transcript_json=None
    )

    attachment = Attachment(
        id=uuid4(),
        organization_id=test_org.id,
        surrogate_id=test_surrogate.id,
        uploaded_by_user_id=test_user.id,
        filename="call.mp3",
        storage_key=f"{test_org.id}/{test_surrogate.id}/call.mp3",
        content_type="audio/mpeg",
        file_size=2048,
        checksum_sha256=uuid4().hex * 2,
        scan_status="clean",
        quarantined=False,
    )
    db.add(attachment)
    db.flush()

    link = InterviewAttachment(
        id=uuid4(),
        interview_id=interview.id,
        attachment_id=attachment.id,
        organization_id=test_org.id,
    )
    db.add(link)
    db.flush()

    response = await authed_client.post(
        f"/interviews/{interview.id}/attachments/{attachment.id}/transcribe",
        json={"language": "en"},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "completed"
    # The storage read runs in the threadpool, not on the event loop.
    assert download_threads and threading.get_ident() not in download_threads


@pytest.mark.asyncio
async def test_interview_summary_requires_ai_enabled(
    authed_client: AsyncClient, db, test_org, test_user, test_surrogate
):
    interview = _create_interview(db, test_org.id, test_surrogate.id, test_user.id)

    response = await authed_client.post(f"/interviews/{interview.id}/ai/summarize")
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_interview_summary_anonymizes_transcript(
    authed_client: AsyncClient, db, test_org, test_user, test_surrogate, monkeypatch
):
    transcript_json = {
        "type": "doc",
        "content": [
            {
                "type": "paragraph",
                "content": [
                    {
                        "type": "text",
                        "text": "Interview with Jane Doe jane.doe@example.com",
                    }
                ],
            }
        ],
    }
    interview = _create_interview(
        db, test_org.id, test_surrogate.id, test_user.id, transcript_json=transcript_json
    )

    settings = AISettings(
        organization_id=test_org.id,
        is_enabled=True,
        provider="gemini",
        model="gemini-3.8-flash",
        current_version=1,
        anonymize_pii=True,
        consent_accepted_at=datetime.now(UTC),
        consent_accepted_by=test_user.id,
        api_key_encrypted=ai_settings_service.encrypt_api_key("sk-test"),
    )
    db.add(settings)
    db.flush()

    captured = []

    class StubProvider:
        async def chat(self, messages, **kwargs):  # noqa: ARG002
            captured.extend(messages)
            return ChatResponse(
                content=(
                    '{"summary":"Ok","key_points":[],"concerns":[],"sentiment":"neutral","follow_up_items":[]}'
                ),
                prompt_tokens=10,
                completion_tokens=5,
                total_tokens=15,
                model="gemini-3.8-flash",
            )

    monkeypatch.setattr(
        "app.services.ai_interview_service.get_provider",
        lambda *_args, **_kwargs: StubProvider(),
    )

    response = await authed_client.post(f"/interviews/{interview.id}/ai/summarize")
    assert response.status_code == 200

    combined = "\n".join(msg.content for msg in captured)
    assert "Jane Doe" not in combined
    assert "jane.doe@example.com" not in combined


@pytest.mark.asyncio
async def test_summarize_all_interviews_loads_tenant_notes_in_one_query(
    db, test_org, test_user, test_surrogate, monkeypatch
):
    from app.services import ai_interview_service

    first_interview = _create_interview(db, test_org.id, test_surrogate.id, test_user.id)
    second_interview = _create_interview(db, test_org.id, test_surrogate.id, test_user.id)
    first_interview.conducted_at = datetime(2026, 1, 1, tzinfo=UTC)
    second_interview.conducted_at = datetime(2026, 1, 2, tzinfo=UTC)

    first_note = interview_note_service.create_note(
        db=db,
        org_id=test_org.id,
        interview=first_interview,
        user_id=test_user.id,
        data=InterviewNoteCreate(content="<p>First tenant note</p>"),
    )
    second_note = interview_note_service.create_note(
        db=db,
        org_id=test_org.id,
        interview=second_interview,
        user_id=test_user.id,
        data=InterviewNoteCreate(content="<p>Second tenant note</p>"),
    )
    other_org = Organization(
        id=uuid4(),
        name="Other Organization",
        slug=f"other-org-{uuid4().hex[:8]}",
    )
    db.add(other_org)
    db.flush()
    cross_tenant_note = InterviewNote(
        id=uuid4(),
        interview_id=first_interview.id,
        organization_id=other_org.id,
        content="<p>Cross tenant secret</p>",
        transcript_version=1,
        author_user_id=test_user.id,
    )
    db.add_all([first_note, second_note, cross_tenant_note])

    settings = AISettings(
        organization_id=test_org.id,
        is_enabled=True,
        provider="gemini",
        model="gemini-3.8-flash",
        current_version=1,
        anonymize_pii=False,
        consent_accepted_at=datetime.now(UTC),
        consent_accepted_by=test_user.id,
        api_key_encrypted=ai_settings_service.encrypt_api_key("sk-test"),
    )
    db.add(settings)
    db.flush()

    captured = []

    class StubProvider:
        async def chat(self, messages, **kwargs):  # noqa: ARG002
            captured.extend(messages)
            return ChatResponse(
                content=(
                    '{"overall_summary":"Ok","timeline":[],"recurring_themes":[],'
                    '"candidate_strengths":[],"areas_of_concern":[],'
                    '"recommended_actions":[]}'
                ),
                prompt_tokens=10,
                completion_tokens=5,
                total_tokens=15,
                model="gemini-3.8-flash",
            )

    monkeypatch.setattr(
        ai_interview_service, "get_provider", lambda *_args, **_kwargs: StubProvider()
    )

    note_selects: list[str] = []

    def capture_sql(conn, cursor, statement, parameters, context, executemany):  # noqa: ARG001
        normalized = " ".join(statement.lower().split())
        if normalized.startswith("select") and " from interview_notes " in normalized:
            note_selects.append(normalized)

    engine = db.get_bind()
    sqlalchemy_event.listen(engine, "before_cursor_execute", capture_sql)
    try:
        await ai_interview_service.summarize_all_interviews(
            db=db,
            surrogate_id=test_surrogate.id,
            org_id=test_org.id,
            user_id=test_user.id,
        )
    finally:
        sqlalchemy_event.remove(engine, "before_cursor_execute", capture_sql)

    assert len(note_selects) == 1
    combined = "\n".join(message.content for message in captured)
    assert "Cross tenant secret" not in combined
    assert combined.index("First tenant note") < combined.index("Second tenant note")


def test_transcription_download_rejects_storage_key_outside_local_root(monkeypatch, tmp_path):
    from app.core.config import settings

    storage_root = tmp_path / "storage"
    (storage_root / "org").mkdir(parents=True)
    (storage_root / "org" / "call.mp3").write_bytes(b"inside-root")
    (tmp_path / "outside.mp3").write_bytes(b"outside-root")
    monkeypatch.setattr(settings, "STORAGE_BACKEND", "local", raising=False)
    monkeypatch.setattr(settings, "LOCAL_STORAGE_PATH", str(storage_root), raising=False)

    assert transcription_service._download_file("org/call.mp3") == b"inside-root"
    with pytest.raises(ValueError, match="Invalid local storage path"):
        transcription_service._download_file("../outside.mp3")
