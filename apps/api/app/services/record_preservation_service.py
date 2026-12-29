"""Protect legal holds and retained match history during deletion."""

import hashlib
from functools import cache
from uuid import UUID

from sqlalchemy import or_, select, text
from sqlalchemy.orm import Session

from app.db.models import (
    EntityNote,
    InterviewNote,
    LegalHold,
    Match,
    Surrogate,
    SurrogateInterview,
    Task,
)

LEGAL_HOLD_ENTITY_ALIASES = {
    "intended_parent": ("intended_parent", "ip"),
    "match_attempt": ("match_attempt", "attempt"),
    "entity_note": ("entity_note", "entity_notes", "note"),
}
PRESERVATION_LOCK_NAMESPACE = 0x43524D50


def legal_hold_entity_types(entity_type: str) -> tuple[str, ...]:
    return LEGAL_HOLD_ENTITY_ALIASES.get(entity_type, (entity_type,))


def legal_hold_ids(holds: dict[str, set[UUID]], entity_type: str) -> set[UUID]:
    return set().union(*(holds.get(alias, set()) for alias in legal_hold_entity_types(entity_type)))


def _lock_key(org_id: UUID) -> dict[str, int]:
    org_key = int.from_bytes(hashlib.blake2s(org_id.bytes, digest_size=4).digest(), signed=True)
    return {"namespace": PRESERVATION_LOCK_NAMESPACE, "org_key": org_key}


def lock_org_preservation(db: Session, org_id: UUID) -> None:
    """Serialize destructive retention and legal holds without locking normal org writes."""
    db.execute(text("SELECT pg_advisory_xact_lock(:namespace, :org_key)"), _lock_key(org_id))


class PreservationDependencyError(ValueError):
    """A record must remain available while preservation dependencies exist."""


DELETE_HOLD_TYPES = {
    "attachments": "attachment",
    "consent_records": "consent_record",
    "custom_field_values": "custom_field_value",
    "email_log_attachments": "email_log_attachment",
    "email_message_attachments": "email_message_attachment",
    "embed_sessions": "embed_session",
    "entity_activity_logs": "entity_activity_log",
    "entity_notes": "entity_note",
    "form_field_mappings": "form_field_mapping",
    "form_intake_drafts": "form_intake_draft",
    "form_intake_links": "form_intake_link",
    "form_submission_drafts": "form_submission_draft",
    "form_submission_files": "form_submission_file",
    "form_submission_match_candidates": "form_submission_match_candidate",
    "form_submissions": "form_submission",
    "forms": "form",
    "intended_parent_status_history": "intended_parent_status_history",
    "intended_parents": "intended_parent",
    "interview_attachments": "interview_attachment",
    "interview_notes": "interview_note",
    "interview_transcript_versions": "interview_transcript_version",
    "journey_featured_images": "journey_featured_image",
    "lead_attribution": "lead_attribution",
    "match_attempts": "match_attempt",
    "match_events": "match_event",
    "matches": "match",
    "medical_record_corrections": "medical_record_correction",
    "medical_records": "medical_record",
    "meta_form_legal_snapshots": "meta_form_legal_snapshot",
    "meta_form_versions": "meta_form_version",
    "meta_forms": "meta_form",
    "published_intake_versions": "published_intake_version",
    "record_collaborators": "record_collaborator",
    "record_scope_migration_reviews": "record_scope_migration_review",
    "record_ticket_links": "record_ticket_link",
    "surrogate_activity_log": "surrogate_activity_log",
    "surrogate_contact_attempts": "surrogate_contact_attempt",
    "surrogate_email_contacts": "surrogate_email_contact",
    "surrogate_interviews": "surrogate_interview",
    "surrogate_profile_hidden_fields": "surrogate_profile_hidden_field",
    "surrogate_profile_overrides": "surrogate_profile_override",
    "surrogate_profile_states": "surrogate_profile_state",
    "surrogate_status_history": "surrogate_status_history",
    "surrogates": "surrogate",
    "tasks": "task",
    "ticket_surrogate_link_candidates": "ticket_surrogate_link_candidate",
    "workflow_resume_jobs": "workflow_resume_job",
}

# Staff deletes also accept table names and the names used by the settings page.
_DELETE_ALIASES = {
    **LEGAL_HOLD_ENTITY_ALIASES,
    "interview_note": LEGAL_HOLD_ENTITY_ALIASES["entity_note"],
    "surrogate_interview": ("interview",),
    "surrogate_activity_log": ("surrogate_activity",),
}


@cache
def _cascade_keys():
    children = {}
    for table in LegalHold.metadata.tables.values():
        for key in table.foreign_key_constraints:
            if key.ondelete == "CASCADE":
                children.setdefault(key.referred_table, []).append(key)
    return children


def _held_rows(table, rows, org_id, holds):
    """Yield existence checks only for tables named by an active hold."""
    kind = DELETE_HOLD_TYPES[table.name]
    ids = set().union(
        *(holds.get(name, ()) for name in (kind, table.name, *_DELETE_ALIASES.get(kind, ())))
    )
    keys = _cascade_keys().get(table, ())
    if ids:
        selected = rows.with_only_columns(table.c.id)
        # Follow nested replies using only IDs. UNION terminates even on a parent cycle.
        if table is InterviewNote.__table__ and None not in ids:
            tree = selected.cte(recursive=True)
            tree = tree.union(
                select(table.c.id).where(
                    table.c.organization_id == org_id, table.c.parent_id == tree.c.id
                )
            )
            selected = select(tree.c.id)
        if None not in ids:
            selected = selected.where(selected.selected_columns.id.in_(ids))
        yield selected.exists()
    for key in keys:
        child = key.table
        if child is table:
            continue
        parent = rows.with_only_columns(*(e.column for e in key.elements)).subquery()
        links = [e.parent == parent.c[e.column.name] for e in key.elements]
        children = select(child).where(*links)
        if "organization_id" in child.c:
            children = children.where(child.c.organization_id == org_id)
        yield from _held_rows(child, children, org_id, holds)


def _is_held(db: Session, record, related: dict[str, set[UUID]] | None = None) -> bool:
    org_id = record.organization_id
    holds: dict[str, set[UUID | None]] = {}
    for kind, entity_id in db.execute(
        select(LegalHold.entity_type, LegalHold.entity_id).where(
            LegalHold.organization_id == org_id, LegalHold.released_at.is_(None)
        )
    ):
        if kind is None:
            return True
        holds.setdefault(kind, set()).add(entity_id)
    if not holds:
        return False
    surrogate_ids = holds.get("surrogate", set()) | holds.get("surrogates", set())
    if surrogate_ids:
        parent = None
        if isinstance(record, (Task, SurrogateInterview)):
            parent = record.surrogate_id
        elif isinstance(record, EntityNote) and record.entity_type == "surrogate":
            parent = record.entity_id
        elif isinstance(record, InterviewNote):
            parent = (
                select(SurrogateInterview.surrogate_id)
                .where(
                    SurrogateInterview.organization_id == org_id,
                    SurrogateInterview.id == record.interview_id,
                )
                .scalar_subquery()
            )
        if parent is not None:
            query = select(Surrogate.id).where(
                Surrogate.organization_id == org_id, Surrogate.id == parent
            )
            if None not in surrogate_ids:
                query = query.where(Surrogate.id.in_(surrogate_ids))
            if db.scalar(query) is not None:
                return True
    for kind, ids in (related or {}).items():
        held = holds.get(kind, set()) | holds.get(kind + "s", set())
        if ids and (None in held or held.intersection(ids)):
            return True
    table = record.__table__
    rows = select(table).where(table.c.organization_id == org_id, table.c.id == record.id)
    checks = list(_held_rows(table, rows, org_id, holds))
    return bool(checks) and db.scalar(select(or_(*checks)))


def lock_for_delete(db: Session, org_id: UUID) -> None:
    db.execute(
        text("SELECT pg_advisory_xact_lock_shared(:namespace, :org_key)"),
        _lock_key(org_id),
    )


def ensure_not_held(db: Session, record, *, lock_record: bool = False) -> None:
    lock_for_delete(db, record.organization_id)
    if lock_record:
        # Take the advisory lock before the row lock that excludes new match references.
        model = type(record)
        db.query(model).filter(
            model.organization_id == record.organization_id, model.id == record.id
        ).populate_existing().with_for_update().one()
    check_locked_record(db, record)


def check_locked_record(
    db: Session, record, *, related: dict[str, set[UUID]] | None = None
) -> None:
    if _is_held(db, record, related):
        raise PreservationDependencyError("Cannot delete a record under legal hold")


def record_match_exists(model, entity_type: str):
    return (
        select(Match.id)
        .where(
            Match.organization_id == model.organization_id,
            getattr(Match, f"{entity_type}_id") == model.id,
        )
        .exists()
    )


def ensure_record_deletable(db: Session, record, entity_type: str) -> None:
    ensure_not_held(db, record, lock_record=True)
    model = type(record)
    if not record.is_archived:
        raise PreservationDependencyError(
            "Cannot permanently delete a record that is no longer archived"
        )
    if (
        db.query(model.id)
        .filter(
            model.organization_id == record.organization_id,
            model.id == record.id,
            record_match_exists(model, entity_type),
        )
        .first()
    ):
        raise PreservationDependencyError(
            "Cannot permanently delete a record with retained match history"
        )
