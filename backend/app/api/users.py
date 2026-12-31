import logging
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.security import hash_password
from app.db.session import get_db
from app.models import Role, User
from app.schemas.user import UserCreate, UserRead, UserUpdate
from app.services.audit_log import log_action

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/users", tags=["Users"])


@router.post("", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def create_user(
    data: UserCreate,
    admin: User = Depends(require_roles(Role.ADMIN)),
    db: Session = Depends(get_db),
) -> User:
    user = User(
        organization_id=admin.organization_id,  # never taken from the request
        email=data.email,
        full_name=data.full_name,
        password_hash=hash_password(data.password.get_secret_value()),
        role=data.role,
    )
    try:
        db.add(user)
        log_action(db, admin, "user.created", user, role=user.role)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, detail="Email is already in use")
    logger.info("User %s created user %s", admin.id, user.id)
    return user


@router.get("", response_model=list[UserRead])
def list_users(
    current: User = Depends(require_roles(Role.ADMIN, Role.AUDITOR)),
    db: Session = Depends(get_db),
) -> list[User]:
    query = (
        select(User)
        .where(User.organization_id == current.organization_id)
        .order_by(User.email)
    )
    return list(db.scalars(query))


@router.patch("/{user_id}", response_model=UserRead)
def update_user(
    user_id: uuid.UUID,
    data: UserUpdate,
    admin: User = Depends(require_roles(Role.ADMIN)),
    db: Session = Depends(get_db),
) -> User:
    user = db.get(User, user_id)
    # Same answer for "missing" and "another organization", to reveal nothing.
    if user is None or user.organization_id != admin.organization_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="User not found")
    if user.id == admin.id:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, detail="You cannot change your own account"
        )

    for field, value in data.model_dump(exclude_none=True).items():
        setattr(user, field, value)
    log_action(db, admin, "user.updated", user, role=user.role, is_active=user.is_active)
    db.commit()
    logger.info("User %s updated user %s", admin.id, user.id)
    return user