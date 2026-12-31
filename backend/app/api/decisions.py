import logging
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.db.session import get_db
from app.models import Decision, ModelVersion, Role, User
from app.schemas.decision import DecisionCreate, DecisionPage, DecisionRead
from app.services.audit_log import log_action

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/decisions", tags=["Decisions"])


@router.post("", response_model=DecisionRead, status_code=status.HTTP_201_CREATED)
def record_decision(
    data: DecisionCreate,
    user: User = Depends(require_roles(Role.ADMIN, Role.DEVELOPER)),
    db: Session = Depends(get_db),
) -> Decision:
    model_version = db.get(ModelVersion, data.model_version_id)
    if model_version is None or model_version.organization_id != user.organization_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Model version not found")

    decision = Decision(
        **data.model_dump(), organization_id=user.organization_id, recorded_by=user.id
    )
    try:
        db.add(decision)
        log_action(db, user, "decision.recorded", decision)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status.HTTP_409_CONFLICT, detail="A decision with this external_id already exists"
        )
    db.refresh(decision)
    logger.info("User %s recorded decision %s", user.id, decision.id)
    return decision


@router.get("", response_model=DecisionPage)
def list_decisions(
    decision_type: str | None = Query(default=None, max_length=100, pattern=r"^[^\x00]*$"),
    model_version_id: uuid.UUID | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0, le=1_000_000),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DecisionPage:
    filters = [Decision.organization_id == user.organization_id]
    if decision_type:
        filters.append(Decision.decision_type == decision_type)
    if model_version_id:
        filters.append(Decision.model_version_id == model_version_id)

    total = db.scalar(select(func.count()).select_from(Decision).where(*filters))
    query = (
        select(Decision)
        .where(*filters)
        .order_by(Decision.recorded_at.desc(), Decision.id)
        .limit(limit)
        .offset(offset)
    )
    return DecisionPage(total=total, items=list(db.scalars(query)))


@router.get("/{decision_id}", response_model=DecisionRead)
def get_decision(
    decision_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Decision:
    decision = db.get(Decision, decision_id)
    if decision is None or decision.organization_id != user.organization_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Decision not found")
    return decision