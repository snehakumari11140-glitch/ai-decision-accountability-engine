import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.config import get_settings
from app.db.session import get_db
from app.models import AuditEvent, Role, User
from app.schemas.checkpoint import CheckpointCreated, CheckpointReport, CheckpointStatus
from app.services.audit_log import verify_organization
from app.services.checkpoints import CheckpointError, CheckpointStore, make_store

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/audit/checkpoints", tags=["Checkpoints"])


def get_store() -> CheckpointStore:
    """Tests replace this with a fake."""
    try:
        return make_store(get_settings())
    except CheckpointError as error:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(error))


def compare(db: Session, user: User, store: CheckpointStore) -> CheckpointReport:
    try:
        saved = store.read(user.organization_id)
    except CheckpointError as error:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, detail=str(error))

    hashes = dict(
        db.execute(
            select(AuditEvent.sequence, AuditEvent.entry_hash).where(
                AuditEvent.organization_id == user.organization_id,
                AuditEvent.sequence.in_([item.sequence for item in saved]),
            )
        ).all()
    )
    rows = [
        CheckpointStatus(
            sequence=item.sequence,
            entry_hash=item.entry_hash,
            stored_at=datetime.fromtimestamp(item.stored_at, timezone.utc),
            matches=hashes.get(item.sequence) == item.entry_hash,
        )
        for item in saved
    ]
    broken = next((row for row in rows if not row.matches), None)
    return CheckpointReport(
        valid=None if not rows else broken is None,
        problem=f"The log no longer matches the checkpoint at entry {broken.sequence}"
        if broken
        else None,
        checkpoints=rows,
    )


@router.get("", response_model=CheckpointReport)
def list_checkpoints(
    user: User = Depends(require_roles(Role.ADMIN, Role.AUDITOR)),
    db: Session = Depends(get_db),
    store: CheckpointStore = Depends(get_store),
) -> CheckpointReport:
    return compare(db, user, store)


@router.post("", response_model=CheckpointCreated, status_code=status.HTTP_201_CREATED)
def create_checkpoint(
    user: User = Depends(require_roles(Role.ADMIN)),
    db: Session = Depends(get_db),
    store: CheckpointStore = Depends(get_store),
) -> CheckpointCreated:
    # Never record a checkpoint for a log that already looks wrong.
    check = verify_organization(db, user.organization_id)
    report = compare(db, user, store)
    if not check["valid"] or report.valid is False:
        raise HTTPException(
            status.HTTP_409_CONFLICT, detail=check["problem"] or report.problem
        )

    latest = db.scalar(
        select(AuditEvent)
        .where(AuditEvent.organization_id == user.organization_id)
        .order_by(AuditEvent.sequence.desc())
        .limit(1)
    )
    last_saved = report.checkpoints[-1].sequence if report.checkpoints else 0
    if latest is None or latest.sequence <= last_saved:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="There are no new entries to save")

    try:
        transaction = store.write(user.organization_id, latest.sequence, latest.entry_hash)
    except CheckpointError as error:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, detail=str(error))
    logger.info("User %s saved a checkpoint at entry %s", user.id, latest.sequence)
    return CheckpointCreated(
        sequence=latest.sequence,
        entry_hash=latest.entry_hash,
        transaction_hash=transaction,
    )