import logging

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.security import (
    DUMMY_HASH,
    create_access_token,
    hash_password,
    verify_password,
)
from app.db.session import get_db
from app.models import Organization, Role, User
from app.schemas.auth import RegisterRequest, Token
from app.schemas.user import UserRead
from app.services.audit_log import log_action

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def register(data: RegisterRequest, db: Session = Depends(get_db)) -> User:
    organization = Organization(name=data.organization_name, slug=data.organization_slug)
    try:
        db.add(organization)
        db.flush()  # sends the INSERT so organization.id exists
        user = User(
            organization_id=organization.id,
            email=data.email,
            full_name=data.full_name,
            password_hash=hash_password(data.password.get_secret_value()),
            role=Role.ADMIN,
        )
        db.add(user)
        log_action(db, user, "user.registered", user, role=user.role)
        db.commit()  # saves all the rows, or none
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Organization name, slug or email is already in use",
        )
    logger.info("Registered organization %s", organization.id)
    return user


@router.post("/login", response_model=Token)
def login(
    form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)
) -> Token:
    # The OAuth2 form calls this field "username"; we put the email in it.
    user = db.scalar(select(User).where(User.email == form.username.strip().lower()))
    password_ok = verify_password(form.password, user.password_hash if user else DUMMY_HASH)

    if (
        user is None
        or not password_ok
        or not user.is_active
        or not db.get(Organization, user.organization_id).is_active
    ):
        logger.warning("Failed login attempt")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return Token(access_token=create_access_token(user.id))


@router.get("/me", response_model=UserRead)
def read_me(user: User = Depends(get_current_user)) -> User:
    return user