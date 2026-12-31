import logging
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.db.session import get_db
from app.models import Decision, Evidence, Role, User
from app.models.evidence import fingerprint
from app.schemas.evidence import EvidenceCreate, EvidenceRead
from app.services.audit_log import log_action

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/decisions/{decision_id}/evidence", tags=["Evidence"])


def find_decision(db: Session, decision_id: uuid.UUID, user: User) -> Decision:
    """Return the decision only if it belongs to the user's organization."""
    decision = db.get(Decision, decision_id)
    if decision is None or decision.organization_id != user.organization_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Decision not found")
    return decision


@router.post("", response_model=EvidenceRead, status_code=status.HTTP_201_CREATED)
def add_evidence(
    decision_id: uuid.UUID,
    data: EvidenceCreate,
    user: User = Depends(require_roles(Role.ADMIN, Role.DEVELOPER)),
    db: Session = Depends(get_db),
) -> Evidence:
    decision = find_decision(db, decision_id, user)
    evidence = Evidence(
        **data.model_dump(),
        decision_id=decision.id,
        content_sha256=fingerprint(data.content),  # computed here, never sent by the caller
        added_by=user.id,
    )
    db.add(evidence)
    log_action(db, user, "evidence.added", evidence)
    db.commit()
    db.refresh(evidence)
    logger.info("User %s added evidence %s", user.id, evidence.id)
    return evidence


@router.get("", response_model=list[EvidenceRead])
def list_evidence(
    decision_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Evidence]:
    decision = find_decision(db, decision_id, user)
    query = (
        select(Evidence)
        .where(Evidence.decision_id == decision.id)
        .order_by(Evidence.created_at, Evidence.id)
    )
    return list(db.scalars(query))