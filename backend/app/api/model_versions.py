import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.db.session import get_db
from app.models import ModelVersion, Role, User
from app.schemas.decision import ModelVersionCreate, ModelVersionRead
from app.services.audit_log import log_action

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/model-versions", tags=["Model versions"])


@router.post("", response_model=ModelVersionRead, status_code=status.HTTP_201_CREATED)
def create_model_version(
    data: ModelVersionCreate,
    user: User = Depends(require_roles(Role.ADMIN, Role.DEVELOPER)),
    db: Session = Depends(get_db),
) -> ModelVersion:
    model_version = ModelVersion(
        **data.model_dump(), organization_id=user.organization_id, created_by=user.id
    )
    try:
        db.add(model_version)
        log_action(db, user, "model_version.registered", model_version)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, detail="This model version already exists")
    logger.info("User %s registered model version %s", user.id, model_version.id)
    return model_version


@router.get("", response_model=list[ModelVersionRead])
def list_model_versions(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> list[ModelVersion]:
    query = (
        select(ModelVersion)
        .where(ModelVersion.organization_id == user.organization_id)
        .order_by(ModelVersion.model_name, ModelVersion.created_at)
    )
    return list(db.scalars(query))