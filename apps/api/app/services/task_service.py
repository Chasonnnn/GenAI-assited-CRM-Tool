"""Task service - business logic for task management."""

import logging
from datetime import UTC, datetime
from typing import Literal
from uuid import UUID

from fastapi import HTTPException, Request
from sqlalchemy import and_, exists, func, or_, select
from sqlalchemy.orm import Session

from app.core.permissions import PermissionKey as P
from app.core.safe_errors import exception_summary
from app.db.enums import OwnerType, Role, TaskStatus, TaskType
from app.db.models import (
    Donor,
    Form,
    FormSubmission,
    IntendedParent,
    Membership,
    Queue,
    Surrogate,
    Task,
    User,
    WorkflowExecution,
    WorkflowResumeJob,
)
from app.schemas.auth import UserSession
from app.schemas.task import (
    BulkCompleteResponse,
    TaskCreate,
    TaskListItem,
    TaskListResponse,
    TaskRead,
    TaskUpdate,
)
from app.services import (
    membership_service,
    permission_service,
    queue_service,
    record_preservation_service,
)
from app.utils.normalization import escape_like_string
from app.utils.pagination import paginate_query_by_offset

TaskLinkedType = Literal["surrogate", "intended_parent", "donor", "none"]

logger = logging.getLogger(__name__)


def _record_shared_entity_activity(
    db: Session,
    task: Task,
    activity_type: str,
    actor_user_id: UUID | None,
    *,
    occurred_at: datetime | None = None,
) -> None:
    if task.match_id:
        from app.db.enums import AuditEventType
        from app.services import audit_service

        audit_service.log_event(
            db,
            task.organization_id,
            AuditEventType(activity_type),
            actor_user_id=actor_user_id,
            target_type="match",
            target_id=task.match_id,
            details={
                "task_id": str(task.id),
                "attempt_id": str(task.attempt_id) if task.attempt_id else None,
            },
        )
    entity_type = (
        "donor" if task.donor_id else "intended_parent" if task.intended_parent_id else None
    )
    entity_id = task.donor_id or task.intended_parent_id
    if entity_type is None or entity_id is None:
        return
    from app.services import entity_activity_service

    entity_activity_service.record_activity(
        db,
        org_id=task.organization_id,
        entity_type=entity_type,
        entity_id=entity_id,
        activity_type=activity_type,
        actor_user_id=actor_user_id,
        details={"task_id": str(task.id)},
        occurred_at=occurred_at,
    )


def user_can_view_donors(
    db: Session,
    org_id: UUID,
    user_id: UUID,
    role: Role | str | None = None,
) -> bool:
    """Resolve donor visibility for a current or prospective task recipient."""
    resolved_role = role.value if isinstance(role, Role) else role
    if resolved_role is None:
        membership = membership_service.get_membership_for_org(db, org_id, user_id)
        if not membership:
            return False
        resolved_role = membership.role
    return permission_service.check_permission(
        db,
        org_id,
        user_id,
        resolved_role,
        P.DONORS_VIEW.value,
    )


def validate_task_subject_ids(
    *,
    surrogate_id: UUID | None,
    intended_parent_id: UUID | None,
    donor_id: UUID | None,
    match_id: UUID | None = None,
) -> None:
    """Reject donor tasks linked to any other subject.

    Surrogate and intended-parent IDs may coexist because match tasks intentionally
    carry both sides of a match.
    """
    if donor_id and (surrogate_id or (intended_parent_id and not match_id)):
        raise ValueError("donor_id cannot be combined with surrogate_id or intended_parent_id")


def _lock_active_donor_for_task(db: Session, org_id: UUID, donor_id: UUID) -> Donor:
    """Fence donor retention and reject new work for archived donor records."""
    donor = (
        db.query(Donor)
        .filter(Donor.organization_id == org_id, Donor.id == donor_id)
        .with_for_update()
        .one_or_none()
    )
    if donor is None:
        raise ValueError("Donor not found")
    if donor.is_archived:
        raise ValueError("Cannot create or relink a task for an archived donor")
    return donor


def _lock_active_donor_task_owner(db: Session, org_id: UUID, owner_id: UUID) -> None:
    membership = (
        db.query(Membership)
        .join(User, User.id == Membership.user_id)
        .filter(
            Membership.organization_id == org_id,
            Membership.user_id == owner_id,
            Membership.is_active.is_(True),
            User.is_active.is_(True),
        )
        .with_for_update(of=Membership)
        .one_or_none()
    )
    if membership is None:
        raise ValueError("Owner user not found in organization")


def validate_task_subject_update(task: Task, data: TaskUpdate) -> None:
    """Validate a partial subject edit against the persisted task."""
    update_data = data.model_dump(exclude_unset=True)
    subject_fields = {"surrogate_id", "intended_parent_id", "donor_id"}
    if not subject_fields.intersection(update_data):
        return
    if task.match_id and any(
        update_data[field] != getattr(task, field)
        for field in subject_fields.intersection(update_data)
    ):
        raise ValueError("Match task participants cannot be changed")

    next_surrogate_id = update_data.get("surrogate_id", task.surrogate_id)
    next_intended_parent_id = update_data.get(
        "intended_parent_id",
        task.intended_parent_id,
    )
    next_donor_id = update_data.get("donor_id", task.donor_id)
    validate_task_subject_ids(
        surrogate_id=next_surrogate_id,
        intended_parent_id=next_intended_parent_id,
        donor_id=next_donor_id,
        match_id=task.match_id,
    )

    current_subject = (task.surrogate_id, task.intended_parent_id, task.donor_id)
    next_subject = (next_surrogate_id, next_intended_parent_id, next_donor_id)
    if task.is_workflow_approval and next_subject != current_subject:
        raise ValueError("Workflow approval task subject cannot be changed")

    # A surrogate+intended-parent pair is reserved for an existing match task.
    if next_surrogate_id and next_intended_parent_id and next_subject != current_subject:
        raise ValueError(
            "surrogate_id and intended_parent_id can coexist only on an existing match task"
        )


def _coerce_task_type(value: str | None, *, task_id: UUID | None = None) -> TaskType:
    """Coerce persisted task type values to known enums with a safe fallback."""
    if not value:
        return TaskType.OTHER
    try:
        return TaskType(value)
    except ValueError:
        logger.warning(
            "Unknown task_type on task=%s value=%s; falling back to %s",
            task_id,
            value,
            TaskType.OTHER.value,
        )
        return TaskType.OTHER


def _sync_task_to_google_best_effort(db: Session, task: Task) -> None:
    """Best-effort outbound Google Tasks sync."""
    try:
        from app.services import google_tasks_sync_service

        google_tasks_sync_service.sync_platform_task_to_google(db, task)
    except Exception as exc:
        logger.warning("Task Google sync failed task=%s error=%s", task.id, exception_summary(exc))


def _delete_task_from_google_best_effort(db: Session, task: Task) -> None:
    """Best-effort deletion from Google Tasks."""
    try:
        from app.services import google_tasks_sync_service

        google_tasks_sync_service.delete_platform_task_from_google(db, task)
    except Exception as exc:
        logger.warning(
            "Task Google delete sync failed task=%s error=%s", task.id, exception_summary(exc)
        )


def create_task(
    db: Session,
    org_id: UUID,
    user_id: UUID,
    data: TaskCreate,
    *,
    emit_events: bool = False,
    commit: bool = True,
) -> Task:
    """Create a new task."""
    validate_task_subject_ids(
        surrogate_id=data.surrogate_id,
        intended_parent_id=data.intended_parent_id,
        donor_id=data.donor_id,
        match_id=data.match_id,
    )
    if data.match_id:
        from app.services.match_work_service import validate_context

        match = validate_context(db, org_id, data.match_id, data.attempt_id, write=True)
        if (
            data.work_source == "donor"
            and not match.donor_id
            or data.work_source == "surrogate"
            and not match.surrogate_id
        ):
            raise ValueError("Task source is not a party in this match")
        if (data.surrogate_id, data.intended_parent_id, data.donor_id) != (
            match.surrogate_id,
            match.intended_parent_id,
            match.donor_id,
        ):
            raise ValueError("Task participants must match its case")
    elif data.attempt_id or data.work_source:
        raise ValueError("attempt_id and work_source require match_id")
    # Determine owner - default to creator if not provided
    owner_type = data.owner_type or "user"
    if owner_type == "queue":
        owner_id = data.owner_id
        if not owner_id:
            raise ValueError("owner_id is required when owner_type is 'queue'")
    else:
        owner_id = data.owner_id or user_id

    if data.donor_id:
        _lock_active_donor_for_task(db, org_id, data.donor_id)
        if owner_type == OwnerType.USER.value:
            _lock_active_donor_task_owner(db, org_id, owner_id)

    task = Task(
        organization_id=org_id,
        created_by_user_id=user_id,
        surrogate_id=data.surrogate_id,
        intended_parent_id=data.intended_parent_id,
        donor_id=data.donor_id,
        match_id=data.match_id,
        attempt_id=data.attempt_id,
        work_source=data.work_source or ("match" if data.match_id else None),
        owner_type=owner_type,
        owner_id=owner_id,
        title=data.title,
        description=data.description,
        task_type=data.task_type.value,
        due_date=data.due_date,
        due_time=data.due_time,
        duration_minutes=data.duration_minutes,
    )
    db.add(task)
    db.flush()
    _record_shared_entity_activity(db, task, "task_created", user_id)
    if not commit:
        return task
    db.commit()
    db.refresh(task)

    dispatch_task_created(db, task, emit_events=emit_events)
    return task


def dispatch_task_created(db: Session, task: Task, *, emit_events: bool = False) -> None:
    """Run task integrations only after the owning transaction has committed."""
    user_id = task.created_by_user_id
    owner_type, owner_id, org_id = task.owner_type, task.owner_id, task.organization_id

    _sync_task_to_google_best_effort(db, task)

    # Notify assignee (if assigned to user different from creator)
    if owner_type == "user" and owner_id != user_id:
        from app.services import task_events

        task_events.notify_task_assigned(
            db=db,
            task=task,
            actor_user_id=user_id,
            assignee_id=owner_id,
        )

    if emit_events:
        from app.services import dashboard_service

        dashboard_service.push_dashboard_stats(db, org_id)


def update_task(
    db: Session,
    task: Task,
    data: TaskUpdate,
    actor_user_id: UUID | None = None,
) -> Task:
    """
    Update task fields.

    Uses exclude_unset=True so only explicitly provided fields are updated.
    None values ARE applied to clear optional fields.

    If actor_user_id is provided, sends notification on assignee change.
    """
    update_data = data.model_dump(exclude_unset=True)
    next_donor_id = update_data.get("donor_id", task.donor_id)
    donor_involved = task.donor_id is not None or next_donor_id is not None
    if donor_involved:
        donor_ids_to_lock = sorted(
            {donor_id for donor_id in (task.donor_id, next_donor_id) if donor_id is not None},
            key=str,
        )
        locked_donors = (
            db.query(Donor)
            .filter(
                Donor.organization_id == task.organization_id,
                Donor.id.in_(donor_ids_to_lock),
            )
            .order_by(Donor.id)
            .with_for_update()
            .all()
        )
        locked_donors_by_id = {donor.id: donor for donor in locked_donors}
        if next_donor_id is not None:
            next_donor = locked_donors_by_id.get(next_donor_id)
            if next_donor is None:
                raise ValueError("Donor not found")
            if next_donor.is_archived:
                raise ValueError("Cannot create or relink a task for an archived donor")

        next_owner_type = update_data.get("owner_type", task.owner_type)
        next_owner_id = update_data.get("owner_id", task.owner_id)
        owner_ids_to_lock = {
            owner_id
            for owner_type, owner_id in (
                (task.owner_type, task.owner_id),
                (next_owner_type, next_owner_id),
            )
            if owner_type == OwnerType.USER.value and owner_id is not None
        }
        for owner_id in sorted(owner_ids_to_lock, key=str):
            _lock_active_donor_task_owner(db, task.organization_id, owner_id)
        locked_task = (
            db.query(Task)
            .filter(
                Task.organization_id == task.organization_id,
                Task.id == task.id,
            )
            .with_for_update()
            .one_or_none()
        )
        if locked_task is None:
            raise ValueError("Task not found")
        task = locked_task
        update_data = data.model_dump(exclude_unset=True)

    validate_task_subject_update(task, data)

    # Track owner for notification
    old_owner_type = task.owner_type
    old_owner_id = task.owner_id
    if "owner_type" in update_data or "owner_id" in update_data:
        owner_type = update_data.get("owner_type", task.owner_type)
        owner_id = update_data.get("owner_id", task.owner_id)
        if not owner_type or not owner_id:
            raise ValueError("owner_type and owner_id must both be provided")
        update_data["owner_type"] = owner_type
        update_data["owner_id"] = owner_id

    next_owner_type = update_data.get("owner_type", task.owner_type)
    next_owner_id = update_data.get("owner_id", task.owner_id)
    next_donor_id = update_data.get("donor_id", task.donor_id)
    remote_identity_must_move = bool(
        task.google_task_id
        and donor_involved
        and (
            next_owner_type != old_owner_type
            or next_owner_id != old_owner_id
            or next_donor_id is None
        )
    )
    if remote_identity_must_move:
        from app.services import google_tasks_cleanup_service

        google_tasks_cleanup_service.enqueue_remote_deletion(
            db,
            org_id=task.organization_id,
            user_id=old_owner_id,
            source_task_id=task.id,
            google_task_id=task.google_task_id,
            google_task_list_id=(
                task.google_task_list_id or google_tasks_cleanup_service.GOOGLE_DEFAULT_TASKLIST_ID
            ),
        )
        task.google_task_id = None
        task.google_task_list_id = None
        task.google_task_updated_at = None

    # Fields that can be cleared (set to None)
    clearable_fields = {
        "due_date",
        "due_time",
        "description",
        "duration_minutes",
        "surrogate_id",
        "intended_parent_id",
        "donor_id",
    }

    for field, value in update_data.items():
        # For clearable fields, allow None; for others, skip None
        if value is None and field not in clearable_fields:
            continue
        if field == "task_type" and value is not None:
            value = value.value
        setattr(task, field, value)

    _record_shared_entity_activity(db, task, "task_updated", actor_user_id)
    db.commit()
    db.refresh(task)

    _sync_task_to_google_best_effort(db, task)

    # Notify new assignee if reassigned (and not self-assign)
    if (
        actor_user_id
        and (update_data.get("owner_type") or update_data.get("owner_id"))
        and update_data.get("owner_type") == "user"
        and update_data.get("owner_id") != old_owner_id
        and update_data.get("owner_id") != actor_user_id
    ):
        from app.services import task_events

        task_events.notify_task_assigned(
            db=db,
            task=task,
            actor_user_id=actor_user_id,
            assignee_id=update_data.get("owner_id"),
        )

    return task


def complete_task(
    db: Session,
    task: Task,
    user_id: UUID,
    commit: bool = True,
    *,
    emit_events: bool = False,
) -> Task:
    """
    Mark task as completed.

    Args:
        commit: If False, uses flush instead of commit (for batch operations).
                Caller is responsible for committing the transaction.
    """
    if task.is_completed:
        return task

    task.is_completed = True
    task.completed_at = datetime.now(UTC)
    task.completed_by_user_id = user_id
    _record_shared_entity_activity(
        db,
        task,
        "task_completed",
        user_id,
        occurred_at=task.completed_at,
    )

    if commit:
        db.commit()
        db.refresh(task)
        _sync_task_to_google_best_effort(db, task)
    else:
        db.flush()

    if commit and emit_events:
        from app.services import dashboard_service

        dashboard_service.push_dashboard_stats(db, task.organization_id)

    return task


def uncomplete_task(
    db: Session,
    task: Task,
    *,
    user_id: UUID | None = None,
    emit_events: bool = False,
) -> Task:
    """Mark task as not completed."""
    occurred_at = datetime.now(UTC)
    task.is_completed = False
    task.completed_at = None
    task.completed_by_user_id = None
    _record_shared_entity_activity(
        db,
        task,
        "task_uncompleted",
        user_id,
        occurred_at=occurred_at,
    )
    db.commit()
    db.refresh(task)
    _sync_task_to_google_best_effort(db, task)
    if emit_events:
        from app.services import dashboard_service

        dashboard_service.push_dashboard_stats(db, task.organization_id)
    return task


def bulk_complete_tasks(
    db: Session,
    session: UserSession,
    task_ids: list[UUID],
) -> BulkCompleteResponse:
    """
    Mark multiple tasks as completed with access and permission checks.

    Returns counts + failures for per-task errors.
    """
    from fastapi import HTTPException

    from app.core.deps import is_owner_or_assignee_or_admin
    from app.services import dashboard_service

    results: dict = {"completed": 0, "failed": []}
    completed_tasks_to_sync: list[Task] = []

    for task_id in task_ids:
        try:
            task = get_task(db, task_id, session.org_id)
            if not task:
                results["failed"].append({"task_id": str(task_id), "reason": "Task not found"})
                continue

            check_task_subject_access(db, task, session)

            if not is_owner_or_assignee_or_admin(
                session, task.created_by_user_id, task.owner_type, task.owner_id
            ):
                results["failed"].append({"task_id": str(task_id), "reason": "Not authorized"})
                continue

            if task.task_type == TaskType.WORKFLOW_APPROVAL.value:
                results["failed"].append(
                    {
                        "task_id": str(task_id),
                        "reason": "Workflow approvals must be resolved via /tasks/{id}/resolve",
                    }
                )
                continue

            if task.is_completed:
                results["completed"] += 1
                continue

            complete_task(db, task, session.user_id, commit=False)
            completed_tasks_to_sync.append(task)
            results["completed"] += 1

        except HTTPException as exc:
            results["failed"].append({"task_id": str(task_id), "reason": exc.detail})
        except Exception as exc:
            logger.error("Bulk complete failed for task %s: %s", task_id, exc)
            results["failed"].append(
                {"task_id": str(task_id), "reason": "An unexpected error occurred"}
            )

    db.commit()
    for completed_task in completed_tasks_to_sync:
        _sync_task_to_google_best_effort(db, completed_task)
    dashboard_service.push_dashboard_stats(db, session.org_id)

    return BulkCompleteResponse(completed=results["completed"], failed=results["failed"])


def get_task(db: Session, task_id: UUID, org_id: UUID) -> Task | None:
    """Get task by ID (org-scoped)."""
    return (
        db.query(Task)
        .filter(
            Task.id == task_id,
            Task.organization_id == org_id,
        )
        .first()
    )


def check_task_subject_access(db: Session, task: Task, session: UserSession) -> None:
    """Validate tenant ownership and record access for every linked task subject."""
    from app.services import record_access_service

    if task.organization_id != session.org_id:
        raise HTTPException(status_code=404, detail="Task not found")
    if task.form_submission_id:
        submission = (
            db.query(FormSubmission.id)
            .join(
                Form,
                and_(
                    Form.id == FormSubmission.form_id,
                    Form.organization_id == FormSubmission.organization_id,
                ),
            )
            .filter(
                FormSubmission.id == task.form_submission_id,
                FormSubmission.organization_id == session.org_id,
            )
            .first()
        )
        if submission is None:
            raise HTTPException(status_code=404, detail="Task not found")
    if task.match_id:
        from app.services.match_access import load as get_match_with_access

        get_match_with_access(db, session, task.match_id)

    # Match tasks may link both a surrogate and an intended parent.
    for kind in ("surrogate", "intended_parent", "donor"):
        record_id = getattr(task, f"{kind}_id")
        if record_id:
            record_access_service.get_record_with_access(db, session, kind, record_id)


def delete_task(
    db: Session,
    task: Task,
    *,
    actor_user_id: UUID | None = None,
    emit_events: bool = False,
    request: Request | None = None,
) -> None:
    """Delete a task."""
    record_preservation_service.ensure_not_held(db, task)
    if not task.donor_id and task.google_task_id:
        _delete_task_from_google_best_effort(db, task)
        # A token refresh can commit and release the lock before the local writes.
        record_preservation_service.ensure_not_held(db, task)
    if request is not None:
        from app.db.enums import AuditEventType
        from app.services import audit_service

        if task.surrogate_id:
            from app.services import activity_service

            activity_service.log_task_deleted(
                db=db,
                surrogate_id=task.surrogate_id,
                organization_id=task.organization_id,
                actor_user_id=actor_user_id,
                task_id=task.id,
                title=task.title,
            )

        audit_service.log_event(
            db=db,
            org_id=task.organization_id,
            event_type=AuditEventType.TASK_DELETED,
            actor_user_id=actor_user_id,
            target_type="task",
            target_id=task.id,
            details={
                "task_type": task.task_type,
                "surrogate_id": str(task.surrogate_id) if task.surrogate_id else None,
                "intended_parent_id": str(task.intended_parent_id)
                if task.intended_parent_id
                else None,
                "donor_id": str(task.donor_id) if task.donor_id else None,
                "owner_id": str(task.owner_id),
                "owner_type": task.owner_type,
            },
            request=request,
        )
    _record_shared_entity_activity(db, task, "task_deleted", actor_user_id)
    if task.donor_id:
        from app.services import google_tasks_cleanup_service

        google_tasks_cleanup_service.enqueue_donor_task_remote_deletions(
            db,
            org_id=task.organization_id,
            task_ids={task.id},
        )
    db.delete(task)
    db.commit()
    if emit_events:
        from app.services import dashboard_service

        dashboard_service.push_dashboard_stats(db, task.organization_id)


def validate_task_owner(
    db: Session,
    org_id: UUID,
    owner_type: str | None,
    owner_id: UUID | None,
    *,
    allow_none: bool = False,
) -> None:
    """Validate that an owner exists within the organization."""
    if owner_type is None:
        if allow_none:
            return
        raise ValueError("Invalid owner_type")

    if owner_type == OwnerType.USER.value:
        if owner_id is None:
            raise ValueError("Owner user not found in organization")
        membership = membership_service.get_membership_for_org(db, org_id, owner_id)
        if not membership:
            raise ValueError("Owner user not found in organization")
        return

    if owner_type == OwnerType.QUEUE.value:
        if owner_id is None:
            raise ValueError("Queue not found or inactive")
        queue = queue_service.get_queue(db, org_id, owner_id)
        if not queue or not queue.is_active:
            raise ValueError("Queue not found or inactive")
        return

    raise ValueError("Invalid owner_type")


def get_task_context(
    db: Session,
    org_id: UUID,
    tasks: list[Task],
) -> dict[str, dict]:
    """Fetch related data for tasks in bulk."""
    if not tasks:
        return {
            "user_names": {},
            "queue_names": {},
            "surrogate_numbers": {},
            "donor_metadata": {},
            "submission_metadata": {},
        }

    user_ids = set()
    queue_ids = set()
    surrogate_ids = set()
    donor_ids = set()
    submission_ids = set()

    for task in tasks:
        if task.owner_type == OwnerType.USER.value:
            user_ids.add(task.owner_id)
        elif task.owner_type == OwnerType.QUEUE.value:
            queue_ids.add(task.owner_id)
        if task.created_by_user_id:
            user_ids.add(task.created_by_user_id)
        if task.completed_by_user_id:
            user_ids.add(task.completed_by_user_id)
        if task.workflow_triggered_by_user_id:
            user_ids.add(task.workflow_triggered_by_user_id)
        if task.surrogate_id:
            surrogate_ids.add(task.surrogate_id)
        if task.donor_id:
            donor_ids.add(task.donor_id)
        if task.form_submission_id:
            submission_ids.add(task.form_submission_id)

    user_names = {}
    if user_ids:
        # Include inactive memberships so historical tasks keep user names.
        users = (
            db.query(User)
            .join(Membership, Membership.user_id == User.id)
            .filter(Membership.organization_id == org_id, User.id.in_(user_ids))
            .all()
        )
        user_names = {user.id: user.display_name for user in users}

    queue_names = {}
    if queue_ids:
        queues = (
            db.query(Queue)
            .filter(
                Queue.organization_id == org_id,
                Queue.id.in_(queue_ids),
            )
            .all()
        )
        queue_names = {queue.id: queue.name for queue in queues}

    surrogate_numbers = {}
    if surrogate_ids:
        surrogates = (
            db.query(Surrogate)
            .filter(
                Surrogate.organization_id == org_id,
                Surrogate.id.in_(surrogate_ids),
            )
            .all()
        )
        surrogate_numbers = {surrogate.id: surrogate.surrogate_number for surrogate in surrogates}

    donor_metadata = {}
    if donor_ids:
        donors = (
            db.query(Donor)
            .filter(
                Donor.organization_id == org_id,
                Donor.id.in_(donor_ids),
            )
            .all()
        )
        donor_metadata = {
            donor.id: {
                "donor_number": donor.donor_number,
                "donor_type": donor.donor_type,
                "donor_name": donor.full_name,
            }
            for donor in donors
        }

    submission_metadata = {}
    if submission_ids:
        submissions = (
            db.query(FormSubmission.id, Form.id.label("form_id"), Form.name.label("form_name"))
            .join(
                Form,
                and_(
                    Form.id == FormSubmission.form_id,
                    Form.organization_id == FormSubmission.organization_id,
                ),
            )
            .filter(
                FormSubmission.organization_id == org_id,
                FormSubmission.id.in_(submission_ids),
            )
            .all()
        )
        submission_metadata = {
            row.id: {
                "form_submission_id": row.id,
                "form_id": row.form_id,
                "form_name": row.form_name,
            }
            for row in submissions
        }

    return {
        "user_names": user_names,
        "queue_names": queue_names,
        "surrogate_numbers": surrogate_numbers,
        "donor_metadata": donor_metadata,
        "submission_metadata": submission_metadata,
    }


def to_task_read(task: Task, context: dict[str, dict]) -> TaskRead:
    """Convert Task model to TaskRead schema."""
    owner_name = None
    if task.owner_type == OwnerType.USER.value:
        owner_name = context["user_names"].get(task.owner_id)
    elif task.owner_type == OwnerType.QUEUE.value:
        owner_name = context["queue_names"].get(task.owner_id)

    created_by_name = context["user_names"].get(task.created_by_user_id)
    completed_by_name = context["user_names"].get(task.completed_by_user_id)
    triggered_by_name = context["user_names"].get(task.workflow_triggered_by_user_id)
    surrogate_number = context["surrogate_numbers"].get(task.surrogate_id)
    donor_metadata = context["donor_metadata"].get(task.donor_id, {})
    submission_metadata = context.get("submission_metadata", {}).get(task.form_submission_id, {})

    return TaskRead(
        work_source=task.work_source,
        match_id=task.match_id,
        attempt_id=task.attempt_id,
        id=task.id,
        surrogate_id=task.surrogate_id,
        intended_parent_id=task.intended_parent_id,
        donor_id=task.donor_id,
        form_submission_id=submission_metadata.get("form_submission_id"),
        form_id=submission_metadata.get("form_id"),
        form_name=submission_metadata.get("form_name"),
        surrogate_number=surrogate_number,
        donor_number=donor_metadata.get("donor_number"),
        donor_type=donor_metadata.get("donor_type"),
        donor_name=donor_metadata.get("donor_name"),
        owner_type=task.owner_type,
        owner_id=task.owner_id,
        owner_name=owner_name,
        created_by_user_id=task.created_by_user_id,
        created_by_name=created_by_name,
        title=task.title,
        description=task.description,
        task_type=_coerce_task_type(task.task_type, task_id=task.id),
        due_date=task.due_date,
        due_time=task.due_time,
        duration_minutes=task.duration_minutes,
        is_completed=task.is_completed,
        completed_at=task.completed_at,
        completed_by_name=completed_by_name,
        status=task.status,
        workflow_execution_id=task.workflow_execution_id,
        workflow_action_type=task.workflow_action_type,
        workflow_action_preview=task.workflow_action_preview,
        workflow_denial_reason=task.workflow_denial_reason,
        workflow_triggered_by_user_id=task.workflow_triggered_by_user_id,
        workflow_triggered_by_name=triggered_by_name,
        due_at=task.due_at,
        created_at=task.created_at,
        updated_at=task.updated_at,
    )


def to_task_list_item(
    task: Task,
    context: dict[str, dict],
) -> TaskListItem:
    """Convert Task model to TaskListItem schema."""
    owner_name = None
    if task.owner_type == OwnerType.USER.value:
        owner_name = context["user_names"].get(task.owner_id)
    elif task.owner_type == OwnerType.QUEUE.value:
        owner_name = context["queue_names"].get(task.owner_id)

    surrogate_number = context["surrogate_numbers"].get(task.surrogate_id)
    donor_metadata = context["donor_metadata"].get(task.donor_id, {})
    submission_metadata = context.get("submission_metadata", {}).get(task.form_submission_id, {})

    return TaskListItem(
        work_source=task.work_source,
        match_id=task.match_id,
        attempt_id=task.attempt_id,
        id=task.id,
        created_by_user_id=task.created_by_user_id,
        surrogate_id=task.surrogate_id,
        intended_parent_id=task.intended_parent_id,
        donor_id=task.donor_id,
        form_submission_id=submission_metadata.get("form_submission_id"),
        form_id=submission_metadata.get("form_id"),
        form_name=submission_metadata.get("form_name"),
        surrogate_number=surrogate_number,
        donor_number=donor_metadata.get("donor_number"),
        donor_type=donor_metadata.get("donor_type"),
        donor_name=donor_metadata.get("donor_name"),
        title=task.title,
        task_type=_coerce_task_type(task.task_type, task_id=task.id),
        owner_type=task.owner_type,
        owner_id=task.owner_id,
        owner_name=owner_name,
        due_date=task.due_date,
        due_time=task.due_time,
        duration_minutes=task.duration_minutes,
        is_completed=task.is_completed,
        status=task.status,
        workflow_action_type=task.workflow_action_type,
        due_at=task.due_at,
        created_at=task.created_at,
    )


def list_tasks(
    db: Session,
    org_id: UUID,
    user_role: str | None = None,
    user_id: UUID | None = None,
    page: int = 1,
    per_page: int = 20,
    q: str | None = None,
    owner_id: UUID | None = None,
    surrogate_id: UUID | None = None,
    intended_parent_id: UUID | None = None,
    donor_id: UUID | None = None,
    donor_type: Literal["egg", "sperm"] | None = None,
    linked_type: TaskLinkedType | None = None,
    match_id: UUID | None = None,
    attempt_id: UUID | None = None,
    include_record_history: bool = False,
    pipeline_id: UUID | None = None,
    is_completed: bool | None = None,
    task_type: TaskType | None = None,
    status: str | None = None,
    due_before: str | None = None,
    due_after: str | None = None,
    my_tasks_user_id: UUID | None = None,
    exclude_approvals: bool = False,
    can_view_donors: bool = False,
    can_view_surrogates: bool = True,
    can_view_intended_parents: bool = True,
):
    """
    List tasks with filters and pagination.

    Args:
        user_role: User's role - used to filter out tasks linked to inaccessible surrogates
        user_id: User's ID - for owner-based surrogate access filtering
        q: Search query - matches title or description (case-insensitive)
        due_before: Filter tasks with due_date <= this date (YYYY-MM-DD)
        due_after: Filter tasks with due_date >= this date (YYYY-MM-DD)
        my_tasks_user_id: If set, returns tasks where user is creator OR owner (user)

    Returns:
        (tasks, total_count)
    """
    from datetime import date

    from app.core.surrogate_access import build_surrogate_visibility_filter
    from app.db.enums import Role
    from app.db.models import Surrogate

    query = db.query(Task).filter(
        Task.organization_id == org_id,
        task_subjects_belong_to_org(org_id),
    )
    from types import SimpleNamespace

    from app.services import permission_policy_service, record_scope_service

    scoped_v2 = user_id is not None and permission_policy_service.is_enabled(db, org_id)
    if scoped_v2:
        query = query.filter(
            record_scope_service.build_linked_visibility_filter(
                db, SimpleNamespace(org_id=org_id, user_id=user_id, role=user_role), Task
            )
        )

    if match_id:
        context_filter = Task.match_id == match_id
        if include_record_history and not attempt_id:
            from app.services import match_queries, match_work_service

            match = match_queries.get_match(db, match_id, org_id)
            if match is None:
                raise HTTPException(status_code=404, detail="Match not found")
            context_filter = or_(
                context_filter, match_work_service.record_history_filter(Task, match)
            )
        query = query.filter(context_filter)
    if attempt_id:
        query = query.filter(Task.attempt_id == attempt_id)
    if user_id and not permission_service.check_permission(
        db,
        org_id,
        user_id,
        user_role.value if isinstance(user_role, Role) else user_role,
        P.MATCHES_VIEW.value,
    ):
        query = query.filter(Task.match_id.is_(None))

    # Donor task access fails closed independently of the surrogate visibility
    # predicate below. A NULL surrogate_id must never make donor tasks public.
    if not can_view_donors:
        query = query.filter(Task.donor_id.is_(None))
    if not can_view_surrogates:
        query = query.filter(Task.surrogate_id.is_(None))
    if not can_view_intended_parents:
        query = query.filter(Task.intended_parent_id.is_(None))

    # Role-based surrogate access filtering for intake specialists:
    # filter out tasks linked to surrogates they can't access.
    if not scoped_v2 and (
        user_role == Role.INTAKE_SPECIALIST.value or user_role == Role.INTAKE_SPECIALIST
    ):
        if user_id:
            accessible_surrogate_ids = select(Surrogate.id).where(
                Surrogate.organization_id == org_id,
                build_surrogate_visibility_filter(
                    db,
                    org_id,
                    user_role,
                    user_id,
                    surrogate_model=Surrogate,
                ),
            )

            query = query.filter(
                or_(
                    Task.surrogate_id.is_(None),  # Tasks without surrogate always visible
                    Task.surrogate_id.in_(accessible_surrogate_ids),
                )
            )
        else:
            # No user_id → tasks without a surrogate only
            query = query.filter(Task.surrogate_id.is_(None))

    # Search filter (title or description)
    if q:
        search_pattern = f"%{escape_like_string(q)}%"
        query = query.filter(
            or_(
                Task.title.ilike(search_pattern, escape="\\"),
                Task.description.ilike(search_pattern, escape="\\"),
            )
        )

    # Optionally exclude workflow approvals from standard task views
    if exclude_approvals:
        query = query.filter(Task.task_type != TaskType.WORKFLOW_APPROVAL.value)

    # My tasks (creator or owner)
    if my_tasks_user_id:
        query = query.filter(
            or_(
                Task.created_by_user_id == my_tasks_user_id,
                (Task.owner_type == OwnerType.USER.value) & (Task.owner_id == my_tasks_user_id),
            )
        )

    # Owner filter (user-owned only)
    if owner_id:
        query = query.filter(
            Task.owner_type == OwnerType.USER.value,
            Task.owner_id == owner_id,
        )

    # Surrogate filter
    if surrogate_id:
        query = query.filter(Task.surrogate_id == surrogate_id)

    # Pipeline filter (only tasks tied to surrogates in pipeline)
    if pipeline_id:
        from app.db.models import PipelineStage

        query = (
            query.join(Surrogate, Task.surrogate_id == Surrogate.id)
            .join(PipelineStage, Surrogate.stage_id == PipelineStage.id)
            .filter(
                Surrogate.organization_id == org_id,
                Surrogate.is_archived.is_(False),
                PipelineStage.pipeline_id == pipeline_id,
            )
        )

    # Intended Parent filter
    if intended_parent_id:
        query = query.filter(Task.intended_parent_id == intended_parent_id)

    if donor_id:
        query = query.filter(Task.donor_id == donor_id)

    if donor_type:
        query = query.join(Donor, Task.donor_id == Donor.id).filter(
            Donor.organization_id == org_id,
            Donor.donor_type == donor_type,
        )

    # Linked record kind filter
    if linked_type == "surrogate":
        query = query.filter(Task.surrogate_id.is_not(None))
    elif linked_type == "intended_parent":
        query = query.filter(Task.intended_parent_id.is_not(None))
    elif linked_type == "donor":
        query = query.filter(Task.donor_id.is_not(None))
    elif linked_type == "none":
        query = query.filter(
            Task.surrogate_id.is_(None),
            Task.intended_parent_id.is_(None),
            Task.donor_id.is_(None),
            Task.match_id.is_(None),
        )

    # Completion filter
    if is_completed is not None:
        query = query.filter(Task.is_completed == is_completed)

    # Type filter
    if task_type:
        query = query.filter(Task.task_type == task_type.value)

    # Status filter (primarily for workflow approvals)
    status_values: list[str] = []
    if status:
        status_values = [s.strip() for s in status.split(",") if s.strip()]
        if status_values:
            query = query.filter(Task.status.in_(status_values))

    # Due date filters
    if due_before:
        try:
            before_date = date.fromisoformat(due_before)
            query = query.filter(Task.due_date <= before_date)
        except ValueError:
            pass  # Invalid date format, skip filter

    if due_after:
        try:
            after_date = date.fromisoformat(due_after)
            query = query.filter(Task.due_date >= after_date)
        except ValueError:
            pass  # Invalid date format, skip filter

    # Order approvals by due_at; standard tasks by completion/due date
    if task_type == TaskType.WORKFLOW_APPROVAL or status_values:
        query = query.order_by(
            Task.due_at.asc().nullslast(),
            Task.created_at.desc(),
        )
    else:
        # Untimed tasks sort after timed ones on the same day, matching the calendar agenda.
        query = query.order_by(
            Task.is_completed.asc(),
            Task.due_date.asc().nullslast(),
            Task.due_time.asc().nullslast(),
            Task.created_at.desc(),
        )

    offset = (page - 1) * per_page
    tasks, total = paginate_query_by_offset(query, offset=offset, limit=per_page)

    return tasks, total


def list_tasks_for_session(
    db: Session,
    request: Request | None,
    session: UserSession,
    *,
    page: int = 1,
    per_page: int = 20,
    q: str | None = None,
    owner_id: UUID | None = None,
    surrogate_id: UUID | None = None,
    intended_parent_id: UUID | None = None,
    donor_id: UUID | None = None,
    donor_type: Literal["egg", "sperm"] | None = None,
    linked_type: TaskLinkedType | None = None,
    match_id: UUID | None = None,
    attempt_id: UUID | None = None,
    include_record_history: bool = False,
    pipeline_id: UUID | None = None,
    is_completed: bool | None = None,
    task_type: TaskType | None = None,
    status: str | None = None,
    due_before: str | None = None,
    due_after: str | None = None,
    my_tasks: bool = False,
    exclude_approvals: bool = False,
) -> TaskListResponse:
    """List tasks scoped to the current session with access checks and PHI auditing."""
    from app.services import phi_access_service, record_access_service

    can_view_donors = user_can_view_donors(db, session.org_id, session.user_id, session.role)
    can_view_surrogates = permission_service.check_permission(
        db,
        session.org_id,
        session.user_id,
        session.role.value,
        P.SURROGATES_VIEW.value,
    )
    can_view_intended_parents = permission_service.check_permission(
        db,
        session.org_id,
        session.user_id,
        session.role.value,
        P.INTENDED_PARENTS_VIEW.value,
    )
    if donor_type and not can_view_donors:
        raise HTTPException(status_code=403, detail="Missing permission: view_donors")
    for kind, record_id in (
        ("surrogate", surrogate_id),
        ("intended_parent", intended_parent_id),
        ("donor", donor_id),
    ):
        if record_id:
            record_access_service.get_record_with_access(db, session, kind, record_id)

    if match_id:
        from app.services import match_access, match_work_service

        match_access.load(db, session, match_id, allow_archived=True)
        match_work_service.validate_context(db, session.org_id, match_id, attempt_id)
    elif attempt_id or include_record_history:
        raise HTTPException(status_code=400, detail="Attempt or record history requires match_id")

    tasks, total = list_tasks(
        db=db,
        org_id=session.org_id,
        user_role=session.role,
        user_id=session.user_id,
        page=page,
        per_page=per_page,
        q=q,
        owner_id=owner_id,
        surrogate_id=surrogate_id,
        intended_parent_id=intended_parent_id,
        donor_id=donor_id,
        donor_type=donor_type,
        linked_type=linked_type,
        match_id=match_id,
        attempt_id=attempt_id,
        include_record_history=include_record_history,
        pipeline_id=pipeline_id,
        is_completed=is_completed,
        task_type=task_type,
        status=status,
        due_before=due_before,
        due_after=due_after,
        my_tasks_user_id=session.user_id if my_tasks else None,
        exclude_approvals=exclude_approvals,
        can_view_donors=can_view_donors,
        can_view_surrogates=can_view_surrogates,
        can_view_intended_parents=can_view_intended_parents,
    )

    # Serialize before the audit commit, which expires each task.
    context = get_task_context(db, session.org_id, tasks)
    items = [to_task_list_item(task, context) for task in tasks]
    phi_access_service.log_phi_access(
        db=db,
        org_id=session.org_id,
        user_id=session.user_id,
        target_type="task_list",
        target_id=None,
        request=request,
        query=q,
        details={
            "count": len(tasks),
            "page": page,
            "per_page": per_page,
            "owner_id": str(owner_id) if owner_id else None,
            "surrogate_id": str(surrogate_id) if surrogate_id else None,
            "intended_parent_id": str(intended_parent_id) if intended_parent_id else None,
            "donor_id": str(donor_id) if donor_id else None,
            "donor_type": donor_type,
            "linked_type": linked_type,
            "pipeline_id": str(pipeline_id) if pipeline_id else None,
            "is_completed": is_completed,
            "task_type": task_type.value if task_type else None,
            "status": status,
            "due_before": due_before,
            "due_after": due_after,
            "my_tasks": my_tasks,
            "exclude_approvals": exclude_approvals,
        },
    )

    pages = (total + per_page - 1) // per_page if per_page > 0 else 0
    return TaskListResponse(
        items=items,
        total=total,
        page=page,
        per_page=per_page,
        pages=pages,
    )


def count_overdue_tasks(
    db: Session,
    org_id: UUID,
    today,
    *,
    can_view_donors: bool = True,
    session: UserSession | None = None,
) -> int:
    """Count overdue tasks for dashboard metrics."""
    filters = [
        Task.organization_id == org_id,
        task_subjects_belong_to_org(org_id),
        Task.is_completed.is_(False),
        Task.task_type != TaskType.WORKFLOW_APPROVAL.value,
        Task.due_date < today,
    ]
    if session is not None:
        from app.services import record_scope_service

        filters.append(record_scope_service.build_linked_visibility_filter(db, session, Task))
    if not can_view_donors:
        filters.append(Task.donor_id.is_(None))
    return db.scalar(select(func.count(Task.id)).where(*filters)) or 0


def list_open_tasks_for_surrogate(
    db: Session,
    surrogate_id: UUID,
    limit: int = 10,
    org_id: UUID | None = None,
) -> list[Task]:
    """List open tasks for a surrogate."""
    query = db.query(Task).filter(
        Task.surrogate_id == surrogate_id,
        Task.is_completed.is_(False),
        Task.task_type != TaskType.WORKFLOW_APPROVAL.value,
    )
    if org_id:
        query = query.filter(Task.organization_id == org_id)
    return query.order_by(Task.due_date.asc()).limit(limit).all()


def iter_tasks_due_in_window(
    db: Session,
    org_id: UUID,
    window_start,
    window_end,
    batch_size: int = 1000,
):
    """Yield tasks due within a time window (org-scoped)."""
    from datetime import datetime as dt

    start_date = window_start.date()
    end_date = window_end.date()
    tzinfo = window_start.tzinfo

    query = (
        db.query(Task)
        .filter(
            Task.organization_id == org_id,
            task_subjects_belong_to_org(org_id),
            Task.due_date.isnot(None),
            Task.due_date >= start_date,
            Task.due_date <= end_date,
            Task.is_completed.is_(False),
            Task.task_type != TaskType.WORKFLOW_APPROVAL.value,
        )
        .order_by(Task.due_date.asc(), Task.id.asc())
    )

    for task in query.yield_per(batch_size):
        if not task.due_date:
            continue
        due_dt = dt.combine(task.due_date, task.due_time or dt.min.time())
        if tzinfo:
            due_dt = due_dt.replace(tzinfo=tzinfo)
        if window_start <= due_dt <= window_end:
            yield task


def iter_overdue_tasks(
    db: Session,
    org_id: UUID,
    today,
    batch_size: int = 1000,
):
    """Yield overdue tasks (org-scoped)."""
    query = (
        db.query(Task)
        .filter(
            Task.organization_id == org_id,
            task_subjects_belong_to_org(org_id),
            Task.due_date.isnot(None),
            Task.due_date < today,
            Task.is_completed.is_(False),
            Task.task_type != TaskType.WORKFLOW_APPROVAL.value,
        )
        .order_by(Task.due_date.asc(), Task.id.asc())
    )

    yield from query.yield_per(batch_size)


def task_subjects_belong_to_org(org_id: UUID):
    """Fail closed if any linked task subject belongs to another organization."""
    return and_(
        or_(
            Task.form_submission_id.is_(None),
            exists()
            .where(
                FormSubmission.id == Task.form_submission_id,
                FormSubmission.organization_id == org_id,
                Form.id == FormSubmission.form_id,
                Form.organization_id == FormSubmission.organization_id,
            )
            .correlate(Task),
        ),
        or_(
            Task.surrogate_id.is_(None),
            exists()
            .where(
                Surrogate.id == Task.surrogate_id,
                Surrogate.organization_id == org_id,
            )
            .correlate(Task),
        ),
        or_(
            Task.intended_parent_id.is_(None),
            exists()
            .where(
                IntendedParent.id == Task.intended_parent_id,
                IntendedParent.organization_id == org_id,
            )
            .correlate(Task),
        ),
        or_(
            Task.donor_id.is_(None),
            exists()
            .where(
                Donor.id == Task.donor_id,
                Donor.organization_id == org_id,
            )
            .correlate(Task),
        ),
    )


def list_user_tasks_due_on(
    db: Session,
    org_id: UUID,
    due_date,
) -> list[Task]:
    """List user-owned tasks due on a specific date."""
    return (
        db.query(Task)
        .filter(
            Task.organization_id == org_id,
            Task.due_date == due_date,
            Task.is_completed.is_(False),
            Task.task_type != TaskType.WORKFLOW_APPROVAL.value,
            Task.owner_type == OwnerType.USER.value,
        )
        .all()
    )


def list_user_tasks_overdue(
    db: Session,
    org_id: UUID,
    today,
) -> list[Task]:
    """List user-owned tasks overdue before a date."""
    return (
        db.query(Task)
        .filter(
            Task.organization_id == org_id,
            Task.due_date < today,
            Task.is_completed.is_(False),
            Task.task_type != TaskType.WORKFLOW_APPROVAL.value,
            Task.owner_type == OwnerType.USER.value,
        )
        .all()
    )


# =============================================================================
# Workflow Approval Functions
# =============================================================================


class WorkflowApprovalError(Exception):
    """Error during workflow approval resolution."""

    def __init__(self, message: str, status_code: int = 400) -> None:
        self.message = message
        self.status_code = status_code
        super().__init__(message)


def resolve_workflow_approval(
    db: Session,
    task_id: UUID,
    org_id: UUID,
    decision: str,
    user_id: UUID,
    reason: str | None = None,
) -> Task:
    """
    Approve or deny a workflow approval task.

    SURROGATE OWNER ONLY - no permission override, no fallback.

    Args:
        db: Database session
        task_id: ID of the approval task
        org_id: Organization context for scoping
        decision: "approve" or "deny"
        user_id: ID of the user making the decision
        reason: Optional denial reason

    Returns:
        The updated task

    Raises:
        WorkflowApprovalError: If resolution fails
    """
    # Lock task row for update
    task = (
        db.query(Task)
        .filter(
            Task.id == task_id,
            Task.organization_id == org_id,
            Task.task_type == TaskType.WORKFLOW_APPROVAL.value,
        )
        .with_for_update()
        .first()
    )

    if not task:
        raise WorkflowApprovalError("Approval task not found", 404)

    # Check if already resolved
    if task.status not in [TaskStatus.PENDING.value, TaskStatus.IN_PROGRESS.value]:
        raise WorkflowApprovalError(f"Task already resolved: {task.status}", 400)

    # Lock execution row to prevent double-resume
    execution = (
        db.query(WorkflowExecution)
        .filter(WorkflowExecution.id == task.workflow_execution_id)
        .with_for_update()
        .first()
    )

    if not execution:
        raise WorkflowApprovalError("Workflow execution not found", 404)

    if execution.paused_task_id != task.id:
        raise WorkflowApprovalError("Execution not waiting on this task", 400)

    # SURROGATE OWNER ONLY - strictly enforced, no exceptions
    if user_id != task.owner_id:
        raise WorkflowApprovalError(
            "Only the surrogate owner can approve or deny this request",
            403,
        )

    # Update task based on decision
    now = datetime.now(UTC)
    if decision == "approve":
        task.status = TaskStatus.COMPLETED.value
        task.is_completed = True
        task.completed_at = now
        task.completed_by_user_id = user_id
    else:  # deny
        task.status = TaskStatus.DENIED.value
        task.workflow_denial_reason = reason or "Denied by surrogate owner"

    task.updated_at = now
    db.flush()

    # Queue resume job with idempotency key
    idempotency_key = f"{execution.id}:{task.workflow_action_index}"
    _queue_workflow_resume_job(
        db,
        execution_id=execution.id,
        task_id=task.id,
        org_id=task.organization_id,
        idempotency_key=idempotency_key,
    )

    db.commit()

    # Log activity with latency metrics
    if task.surrogate_id:
        _log_approval_activity(db, task, decision, user_id, now)

    logger.info(f"Workflow approval {task.id} resolved: {decision} by user {user_id}")

    return task


def _queue_workflow_resume_job(
    db: Session,
    execution_id: UUID,
    task_id: UUID,
    org_id: UUID,
    idempotency_key: str,
) -> WorkflowResumeJob | None:
    """Queue a workflow resume job with idempotency."""
    from sqlalchemy.exc import IntegrityError

    from app.db.enums import JobType
    from app.services import job_service

    resume_job = WorkflowResumeJob(
        idempotency_key=idempotency_key,
        execution_id=execution_id,
        task_id=task_id,
        status="pending",
    )

    try:
        with db.begin_nested():
            db.add(resume_job)
            db.flush()
    except IntegrityError:
        # Job already exists (idempotency)
        logger.info(f"Resume job already exists for key {idempotency_key}")
        return None

    job = job_service.enqueue_job_if_absent(
        db,
        org_id=org_id,
        job_type=JobType.WORKFLOW_RESUME,
        payload={
            "execution_id": str(execution_id),
            "task_id": str(task_id),
            "idempotency_key": idempotency_key,
        },
        idempotency_key=idempotency_key,
        commit=False,
    )
    if job is None:
        logger.info(f"Resume job already scheduled for key {idempotency_key}")

    logger.info(f"Queued resume job for execution {execution_id}")
    return resume_job


def _log_approval_activity(
    db: Session,
    task: Task,
    decision: str,
    user_id: UUID,
    resolved_at: datetime,
) -> None:
    """Log approval activity with latency metrics."""
    from app.db.enums import SurrogateActivityType
    from app.services import activity_service

    latency_hours = (resolved_at - task.created_at).total_seconds() / 3600

    activity_service.log_activity(
        db=db,
        surrogate_id=task.surrogate_id,
        organization_id=task.organization_id,
        activity_type=SurrogateActivityType.WORKFLOW_APPROVAL_RESOLVED,
        actor_user_id=user_id,
        details={
            "task_id": str(task.id),
            "workflow_execution_id": str(task.workflow_execution_id),
            "action_type": task.workflow_action_type,
            "decision": decision,
            "triggered_by_user_id": str(task.workflow_triggered_by_user_id)
            if task.workflow_triggered_by_user_id
            else None,
            "approval_latency_hours": round(latency_hours, 2),
        },
    )


def expire_approval_task(
    db: Session,
    task: Task,
) -> None:
    """Mark an approval task as expired and queue resume job."""
    now = datetime.now(UTC)

    if task.status not in [TaskStatus.PENDING.value, TaskStatus.IN_PROGRESS.value]:
        logger.info("Skip expiring task %s with status %s", task.id, task.status)
        return

    # Mark as expired
    task.status = TaskStatus.EXPIRED.value
    task.workflow_denial_reason = "Approval timed out"
    task.updated_at = now

    # Queue resume job
    if task.workflow_execution_id and task.workflow_action_index is not None:
        idempotency_key = f"{task.workflow_execution_id}:{task.workflow_action_index}"
        _queue_workflow_resume_job(
            db,
            execution_id=task.workflow_execution_id,
            task_id=task.id,
            org_id=task.organization_id,
            idempotency_key=idempotency_key,
        )

    db.commit()

    # Notify owner that approval expired
    from app.db.enums import NotificationType
    from app.services import notification_service

    if notification_service.should_notify(
        db, task.owner_id, task.organization_id, "approval_timeouts"
    ):
        notification_service.create_notification(
            db=db,
            org_id=task.organization_id,
            user_id=task.owner_id,
            type=NotificationType.WORKFLOW_APPROVAL_EXPIRED,
            title="Workflow Approval Expired",
            body=f"Approval task timed out: {task.title}",
            entity_type="task",
            entity_id=task.id,
            dedupe_key=f"workflow_approval_expired:{task.id}",
            dedupe_window_hours=None,
        )

    logger.info(f"Expired approval task {task.id}")


def invalidate_pending_approvals_for_surrogate(
    db: Session,
    surrogate_id: UUID,
    reason: str,
    actor_user_id: UUID,
) -> int:
    """
    Invalidate all pending approval tasks for a surrogate.

    Called when surrogate owner changes while approvals are pending.
    Returns count of invalidated tasks.
    """
    from app.db.enums import WorkflowExecutionStatus
    from app.db.models import AutomationWorkflow
    from app.services.workflow_engine_core import complete_paused_executions

    pending_tasks = (
        db.query(Task)
        .join(
            Surrogate,
            (Surrogate.id == Task.surrogate_id)
            & (Surrogate.organization_id == Task.organization_id),
        )
        .filter(
            Task.surrogate_id == surrogate_id,
            Task.task_type == TaskType.WORKFLOW_APPROVAL.value,
            Task.status.in_([TaskStatus.PENDING.value, TaskStatus.IN_PROGRESS.value]),
        )
        .all()
    )

    execution_ids = {
        task.workflow_execution_id
        for task in pending_tasks
        if task.workflow_execution_id is not None
    }
    organization_ids = {task.organization_id for task in pending_tasks}
    executions_by_id: dict[UUID, WorkflowExecution] = {}
    if execution_ids:
        executions = db.scalars(
            select(WorkflowExecution)
            .where(
                WorkflowExecution.id.in_(execution_ids),
                WorkflowExecution.organization_id.in_(organization_ids),
            )
            .order_by(WorkflowExecution.id)
            .with_for_update()
            .execution_options(populate_existing=True)
        ).all()
        executions_by_id = {execution.id: execution for execution in executions}

    workflow_ids = {
        e.workflow_id for e in executions_by_id.values() if e.entity_type == "form_submission"
    }
    workflows_by_id = (
        {
            w.id: w
            for w in db.query(AutomationWorkflow)
            .filter(
                AutomationWorkflow.id.in_(workflow_ids),
                AutomationWorkflow.organization_id.in_(organization_ids),
            )
            .all()
        }
        if workflow_ids
        else {}
    )
    completions = []
    count = 0
    for task in pending_tasks:
        # Mark task as denied
        task.status = TaskStatus.DENIED.value
        task.workflow_denial_reason = reason
        task.updated_at = datetime.now(UTC)

        # Cancel workflow execution
        if task.workflow_execution_id:
            execution = executions_by_id.get(task.workflow_execution_id)

            if (
                execution
                and execution.organization_id == task.organization_id
                and execution.status == WorkflowExecutionStatus.PAUSED.value
            ):
                completions.append(
                    (
                        execution,
                        workflows_by_id.get(execution.workflow_id),
                        execution.paused_at_action_index,
                    )
                )
                execution.status = WorkflowExecutionStatus.CANCELED.value
                execution.error_message = reason
                execution.paused_at_action_index = None
                execution.paused_task_id = None

        count += 1

    if count > 0:
        complete_paused_executions(db, completions)
        logger.info(
            f"Invalidated {count} pending approval(s) for surrogate {surrogate_id}: {reason}"
        )

    return count
