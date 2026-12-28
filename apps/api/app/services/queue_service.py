"""Queue management service with claim/release and audit logging."""

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import and_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.enums import OwnerType, SurrogateActivityType
from app.db.models import Queue, QueueMember, Surrogate, SurrogateActivityLog, User
from app.services import activity_service, approval_handoff_service, permission_policy_service


class QueueServiceError(Exception):
    """Base exception for queue service errors."""

    pass


class QueueNotFoundError(QueueServiceError):
    """Queue not found."""

    pass


class SurrogateNotFoundError(QueueServiceError):
    """Surrogate not found."""

    pass


class SurrogateAlreadyClaimedError(QueueServiceError):
    """Surrogate is already claimed by a user (not in a queue)."""

    pass


class SurrogateNotInQueueError(QueueServiceError):
    """Surrogate is not in a queue (cannot release)."""

    pass


class DuplicateQueueNameError(QueueServiceError):
    """Queue name already exists in org."""

    pass


class NotQueueMemberError(QueueServiceError):
    """User is not a member of the queue."""

    pass


class NotAllowedQueueError(QueueServiceError):
    """Surrogate is in a queue the caller isn't allowed to claim from."""

    pass


class QueueMemberExistsError(QueueServiceError):
    """Queue member already exists."""

    pass


class QueueMemberNotFoundError(QueueServiceError):
    """Queue member not found."""

    pass


class QueueMemberUserNotFoundError(QueueServiceError):
    """User not found in org."""

    pass


DEFAULT_QUEUE_NAME = "Unassigned"
SURROGATE_POOL_QUEUE_NAME = "Surrogate Pool"


# =============================================================================
# Queue CRUD
# =============================================================================


def list_queues(
    db: Session,
    org_id: UUID,
    include_inactive: bool = False,
) -> list[Queue]:
    """List queues for an organization."""
    query = select(Queue).where(Queue.organization_id == org_id)
    if not include_inactive:
        query = query.where(Queue.is_active.is_(True))
    query = query.order_by(Queue.name)
    return list(db.execute(query).scalars().all())


def get_queue(db: Session, org_id: UUID, queue_id: UUID) -> Queue | None:
    """Get a single queue by ID."""
    return db.execute(
        select(Queue).where(and_(Queue.id == queue_id, Queue.organization_id == org_id))
    ).scalar_one_or_none()


def create_queue(
    db: Session,
    org_id: UUID,
    name: str,
    description: str | None = None,
) -> Queue:
    """Create a new queue."""
    queue = Queue(
        organization_id=org_id,
        name=name.strip(),
        description=description.strip() if description else None,
    )
    try:
        db.add(queue)
        db.flush()
    except IntegrityError:
        db.rollback()
        raise DuplicateQueueNameError(f"Queue '{name}' already exists")
    return queue


def update_queue(
    db: Session,
    org_id: UUID,
    queue_id: UUID,
    name: str | None = None,
    description: str | None = None,
    is_active: bool | None = None,
) -> Queue:
    """Update a queue."""
    permission_policy_service.lock_configuration(db, org_id)
    queue = get_queue(db, org_id, queue_id)
    if not queue:
        raise QueueNotFoundError(f"Queue {queue_id} not found")

    if (name is not None and name.strip() != queue.name) or is_active is False:
        _require_pool_queue_editable(db, org_id, queue)
    if name is not None:
        queue.name = name.strip()
    if description is not None:
        queue.description = description.strip() if description else None
    if is_active is not None:
        queue.is_active = is_active

    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise DuplicateQueueNameError(f"Queue '{name}' already exists")
    return queue


def delete_queue(db: Session, org_id: UUID, queue_id: UUID) -> None:
    """Soft-delete a queue (set is_active=False)."""
    permission_policy_service.lock_configuration(db, org_id)
    queue = get_queue(db, org_id, queue_id)
    if not queue:
        raise QueueNotFoundError(f"Queue {queue_id} not found")
    _require_pool_queue_editable(db, org_id, queue)
    queue.is_active = False
    db.flush()


def get_or_create_default_queue(db: Session, org_id: UUID) -> Queue:
    """
    Get the system default queue for an org, creating it if missing.

    This is used for system-created/unassigned surrogates so every surrogate always has an owner.
    """
    queue = db.execute(
        select(Queue).where(
            and_(
                Queue.organization_id == org_id,
                Queue.name == DEFAULT_QUEUE_NAME,
            )
        )
    ).scalar_one_or_none()

    if queue:
        if not queue.is_active:
            queue.is_active = True
            db.flush()
        return queue

    try:
        return create_queue(
            db=db,
            org_id=org_id,
            name=DEFAULT_QUEUE_NAME,
            description="System default queue",
        )
    except DuplicateQueueNameError:
        # Race condition: another transaction created it
        queue = db.execute(
            select(Queue).where(
                and_(
                    Queue.organization_id == org_id,
                    Queue.name == DEFAULT_QUEUE_NAME,
                )
            )
        ).scalar_one_or_none()
        if queue:
            return queue
        raise


def get_or_create_surrogate_pool_queue(db: Session, org_id: UUID) -> Queue:
    """
    Get the Surrogate Pool queue for an org, creating it if missing.

    V2 holds post-approval surrogates permanently; V1 supports individual claiming.
    All case_manager/admin/developer users are automatically members.
    """
    permission_policy_service.lock_configuration(db, org_id)
    queue = db.execute(
        select(Queue).where(
            and_(
                Queue.organization_id == org_id,
                Queue.name == SURROGATE_POOL_QUEUE_NAME,
            )
        )
    ).scalar_one_or_none()

    if queue:
        if not queue.is_active:
            queue.is_active = True
            db.flush()
        return queue

    try:
        with db.begin_nested():
            queue = Queue(
                organization_id=org_id,
                name=SURROGATE_POOL_QUEUE_NAME,
                description="Shared post-approval surrogates",
            )
            db.add(queue)
            db.flush()
            from app.db.enums import Role
            from app.db.models import Membership

            manager_roles = [Role.CASE_MANAGER.value, Role.ADMIN.value, Role.DEVELOPER.value]
            user_ids = (
                db.query(Membership.user_id)
                .filter(
                    Membership.organization_id == org_id,
                    Membership.role.in_(manager_roles),
                    Membership.is_active.is_(True),
                )
                .all()
            )
            db.add_all(QueueMember(queue_id=queue.id, user_id=user_id) for (user_id,) in user_ids)
            db.flush()
        return queue
    except IntegrityError:
        queue = (
            db.query(Queue)
            .filter_by(organization_id=org_id, name=SURROGATE_POOL_QUEUE_NAME)
            .first()
        )
        if queue is not None:
            return queue
        raise


def _require_pool_queue_editable(db, org_id, queue):
    from app.services import record_scope_service

    if queue.name != SURROGATE_POOL_QUEUE_NAME or not permission_policy_service.is_enabled(
        db, org_id
    ):
        return
    referenced = (
        db.query(Surrogate.id)
        .filter(
            Surrogate.organization_id == org_id,
            Surrogate.owner_type == OwnerType.QUEUE.value,
            Surrogate.owner_id == queue.id,
            record_scope_service.build_phase_filter(org_id, "surrogate", "post_approval"),
        )
        .first()
    )
    if referenced:
        raise approval_handoff_service.SharedSurrogatePoolError(
            "The shared Surrogate Pool cannot be renamed or deactivated while it owns post-approval records."
        )


# =============================================================================
# Claim / Release (Atomic with Audit)
# =============================================================================


def claim_surrogate(
    db: Session,
    org_id: UUID,
    surrogate_id: UUID,
    claimer_user_id: UUID,
    *,
    allowed_queue_ids: set[UUID] | None = None,
) -> Surrogate:
    """
    Claim a surrogate from a queue. Atomic operation.

    - Surrogate must be owner_type="queue" (in a queue)
    - Sets owner_type="user", owner_id=claimer
    - Logs activity for audit trail
    - Returns 409-style error if already claimed
    """
    permission_policy_service.lock_configuration(db, org_id)
    # Lock row for update (atomic claim)
    surrogate = db.execute(
        select(Surrogate)
        .where(and_(Surrogate.id == surrogate_id, Surrogate.organization_id == org_id))
        .with_for_update()
        .execution_options(populate_existing=True)
    ).scalar_one_or_none()

    if not surrogate:
        raise SurrogateNotFoundError(f"Surrogate {surrogate_id} not found")

    approval_handoff_service.require_surrogate_owner_allowed(db, surrogate, "user", claimer_user_id)
    if surrogate.owner_type != OwnerType.QUEUE.value:
        raise SurrogateAlreadyClaimedError("Surrogate is already owned by a user, not in a queue")

    if allowed_queue_ids is not None and surrogate.owner_id not in allowed_queue_ids:
        raise NotAllowedQueueError("Surrogate is not in an allowed queue for claiming")

    # Check if user is a member of the queue (if queue has members)
    queue = db.query(Queue).filter(Queue.id == surrogate.owner_id).first()
    if queue and queue.members:
        is_member = any(m.user_id == claimer_user_id for m in queue.members)
        if not is_member:
            raise NotQueueMemberError(
                f"You are not a member of queue '{queue.name}' and cannot claim surrogates from it"
            )

    old_queue_id = surrogate.owner_id

    # Transfer ownership to user
    surrogate.owner_type = OwnerType.USER.value
    surrogate.owner_id = claimer_user_id
    surrogate.assigned_at = datetime.now(UTC)

    # Log activity
    activity_service.log_activity(
        db=db,
        surrogate_id=surrogate_id,
        organization_id=org_id,
        activity_type=SurrogateActivityType.SURROGATE_CLAIMED,
        actor_user_id=claimer_user_id,
        details={
            "from_queue_id": str(old_queue_id) if old_queue_id else None,
            "to_user_id": str(claimer_user_id),
        },
    )

    return surrogate


def release_surrogate(
    db: Session,
    org_id: UUID,
    surrogate_id: UUID,
    queue_id: UUID,
    releaser_user_id: UUID,
) -> Surrogate:
    """
    Release a surrogate back to a queue.

    - Surrogate must be owner_type="user"
    - Sets owner_type="queue", owner_id=queue_id
    - Logs activity for audit trail
    """
    # Verify queue exists
    permission_policy_service.lock_configuration(db, org_id)
    queue = get_queue(db, org_id, queue_id)
    if not queue or not queue.is_active:
        raise QueueNotFoundError(f"Queue {queue_id} not found or inactive")

    # Lock row for update
    surrogate = db.execute(
        select(Surrogate)
        .where(and_(Surrogate.id == surrogate_id, Surrogate.organization_id == org_id))
        .with_for_update()
        .execution_options(populate_existing=True)
    ).scalar_one_or_none()

    if not surrogate:
        raise SurrogateNotFoundError(f"Surrogate {surrogate_id} not found")

    approval_handoff_service.require_surrogate_owner_allowed(db, surrogate, "queue", queue_id)
    if approval_handoff_service.normalize_shared_surrogate_pool(db, surrogate, releaser_user_id):
        return surrogate
    old_owner_id = surrogate.owner_id

    # Transfer ownership to queue
    surrogate.owner_type = OwnerType.QUEUE.value
    surrogate.owner_id = queue_id
    surrogate.assigned_at = None

    # Log activity
    activity_service.log_activity(
        db=db,
        surrogate_id=surrogate_id,
        organization_id=org_id,
        activity_type=SurrogateActivityType.SURROGATE_RELEASED,
        actor_user_id=releaser_user_id,
        details={
            "from_user_id": str(old_owner_id) if old_owner_id else None,
            "to_queue_id": str(queue_id),
        },
    )

    return surrogate


def release_user_surrogates_to_unassigned(
    db: Session,
    org_id: UUID,
    owner_user_id: UUID,
    actor_user_id: UUID | None,
) -> int:
    """Release every surrogate owned by a departing member to Unassigned.

    The caller owns the transaction. Rows are locked and scoped to the
    organization so concurrent offboarding cannot move another organization's
    or another user's surrogates.
    """
    permission_policy_service.lock_configuration(db, org_id)
    queue = get_or_create_default_queue(db, org_id)
    surrogate_ids = list(
        db.execute(
            select(Surrogate.id)
            .where(
                and_(
                    Surrogate.organization_id == org_id,
                    Surrogate.owner_type == OwnerType.USER.value,
                    Surrogate.owner_id == owner_user_id,
                )
            )
            .with_for_update()
        )
        .scalars()
        .all()
    )

    if not surrogate_ids:
        return 0

    released_count = len(surrogate_ids)
    if permission_policy_service.is_enabled(db, org_id):
        from app.services import record_scope_service

        shared = (
            db.query(Surrogate)
            .filter(
                Surrogate.organization_id == org_id,
                Surrogate.id.in_(surrogate_ids),
                record_scope_service.build_phase_filter(org_id, "surrogate", "post_approval"),
            )
            .all()
        )
        for record in shared:
            approval_handoff_service.normalize_shared_surrogate_pool(db, record, actor_user_id)
        shared_ids = {record.id for record in shared}
        surrogate_ids = [record_id for record_id in surrogate_ids if record_id not in shared_ids]

    db.execute(
        update(Surrogate)
        .where(
            Surrogate.organization_id == org_id,
            Surrogate.owner_type == OwnerType.USER.value,
            Surrogate.owner_id == owner_user_id,
            Surrogate.id.in_(surrogate_ids),
        )
        .values(
            owner_type=OwnerType.QUEUE.value,
            owner_id=queue.id,
            assigned_at=None,
        )
        .execution_options(synchronize_session=False)
    )
    db.add_all(
        [
            SurrogateActivityLog(
                surrogate_id=surrogate_id,
                organization_id=org_id,
                activity_type=SurrogateActivityType.SURROGATE_RELEASED.value,
                actor_user_id=actor_user_id,
                details={
                    "from_user_id": str(owner_user_id),
                    "to_queue_id": str(queue.id),
                    "reason": "owner_removed_from_organization",
                },
            )
            for surrogate_id in surrogate_ids
        ]
    )
    db.flush()
    return released_count


def assign_surrogate_to_queue(
    db: Session,
    org_id: UUID,
    surrogate_id: UUID,
    queue_id: UUID,
    assigner_user_id: UUID,
) -> Surrogate:
    """
    Assign a surrogate to a queue (admin action).
    Works whether surrogate is currently user-owned or queue-owned.
    """
    # Verify queue exists
    permission_policy_service.lock_configuration(db, org_id)
    queue = get_queue(db, org_id, queue_id)
    if not queue or not queue.is_active:
        raise QueueNotFoundError(f"Queue {queue_id} not found or inactive")

    surrogate = db.execute(
        select(Surrogate)
        .where(and_(Surrogate.id == surrogate_id, Surrogate.organization_id == org_id))
        .with_for_update()
        .execution_options(populate_existing=True)
    ).scalar_one_or_none()

    if not surrogate:
        raise SurrogateNotFoundError(f"Surrogate {surrogate_id} not found")

    approval_handoff_service.require_surrogate_owner_allowed(db, surrogate, "queue", queue_id)
    if approval_handoff_service.normalize_shared_surrogate_pool(db, surrogate, assigner_user_id):
        return surrogate
    old_owner_type = surrogate.owner_type
    old_owner_id = surrogate.owner_id

    # Assign to queue
    surrogate.owner_type = OwnerType.QUEUE.value
    surrogate.owner_id = queue_id
    surrogate.assigned_at = None

    # Log activity
    activity_service.log_activity(
        db=db,
        surrogate_id=surrogate_id,
        organization_id=org_id,
        activity_type=SurrogateActivityType.SURROGATE_ASSIGNED_TO_QUEUE,
        actor_user_id=assigner_user_id,
        details={
            "from_owner_type": old_owner_type,
            "from_owner_id": str(old_owner_id) if old_owner_id else None,
            "to_queue_id": str(queue_id),
        },
    )

    return surrogate


def add_queue_member(
    db: Session,
    org_id: UUID,
    queue_id: UUID,
    user_id: UUID,
) -> tuple[QueueMember, User]:
    """Add a user to a queue."""
    # Users are org-scoped via Membership (not a direct FK on User).
    from app.services import membership_service

    membership = membership_service.get_membership_for_org(db, org_id, user_id)
    user = membership.user if membership else None
    if not user:
        raise QueueMemberUserNotFoundError("User not found")

    existing = (
        db.query(QueueMember)
        .filter(
            QueueMember.queue_id == queue_id,
            QueueMember.user_id == user_id,
        )
        .first()
    )
    if existing:
        raise QueueMemberExistsError("User is already a member of this queue")

    member = QueueMember(queue_id=queue_id, user_id=user_id)
    db.add(member)
    db.commit()
    db.refresh(member)

    return member, user


def remove_queue_member(
    db: Session,
    org_id: UUID,
    queue_id: UUID,
    user_id: UUID,
) -> None:
    """Remove a user from a queue of the organization."""
    result = (
        db.query(QueueMember)
        .filter(
            QueueMember.queue_id == queue_id,
            QueueMember.user_id == user_id,
            QueueMember.queue_id.in_(select(Queue.id).where(Queue.organization_id == org_id)),
        )
        .delete(synchronize_session=False)
    )

    if not result:
        raise QueueMemberNotFoundError("Member not found")

    db.commit()
