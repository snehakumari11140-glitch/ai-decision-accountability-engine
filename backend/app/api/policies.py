import logging
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.db.session import get_db
from app.models import Policy, Role, User
from app.schemas.policy import PolicyCreate, PolicyRead, PolicyUpdate
from app.services.audit_log import log_action

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/policies", tags=["Policies"])


@router.post("", response_model=PolicyRead, status_code=status.HTTP_201_CREATED)
def create_policy(
    data: PolicyCreate,
    admin: User = Depends(require_roles(Role.ADMIN)),
    db: Session = Depends(get_db),
) -> Policy:
    policy = Policy(
        **data.model_dump(), organization_id=admin.organization_id, created_by=admin.id
    )
    try:
        db.add(policy)
        log_action(db, admin, "policy.created", policy)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, detail="A policy with this name exists")
    logger.info("User %s created policy %s", admin.id, policy.id)
    return policy


@router.get("", response_model=list[PolicyRead])
def list_policies(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> list[Policy]:
    query = (
        select(Policy)
        .where(Policy.organization_id == user.organization_id)
        .order_by(Policy.name)
    )
    return list(db.scalars(query))


@router.patch("/{policy_id}", response_model=PolicyRead)
def update_policy(
    policy_id: uuid.UUID,
    data: PolicyUpdate,
    admin: User = Depends(require_roles(Role.ADMIN)),
    db: Session = Depends(get_db),
) -> Policy:
    policy = db.get(Policy, policy_id)
    if policy is None or policy.organization_id != admin.organization_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Policy not found")
    policy.is_active = data.is_active
    log_action(db, admin, "policy.switched", policy, is_active=data.is_active)
    db.commit()
    logger.info("User %s set policy %s active=%s", admin.id, policy.id, policy.is_active)
    return policy