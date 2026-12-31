import logging
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from openai import OpenAI
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.api.evidence import find_decision
from app.core.config import get_settings
from app.db.session import get_db
from app.models import DecisionExplanation, Role, User
from app.schemas.explanation import ExplanationRead
from app.services.audit_log import log_action
from app.services.explainer import ExplanationError, make_client
from app.services.explanation_graph import run_explanation_workflow

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/decisions/{decision_id}/explanations", tags=["Explanations"])

MAX_PER_DECISION = 3  # each one costs money


def get_explainer() -> tuple[OpenAI, str]:
    """The AI client and model name. Tests replace this with a fake."""
    settings = get_settings()
    try:
        return make_client(settings), settings.openai_model
    except ExplanationError as error:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(error))


@router.post("", response_model=ExplanationRead, status_code=status.HTTP_201_CREATED)
def create_explanation(
    decision_id: uuid.UUID,
    user: User = Depends(require_roles(Role.ADMIN, Role.DEVELOPER, Role.REVIEWER)),
    db: Session = Depends(get_db),
    explainer: tuple[OpenAI, str] = Depends(get_explainer),
) -> DecisionExplanation:
    decision = find_decision(db, decision_id, user)
    existing = db.scalar(
        select(func.count())
        .select_from(DecisionExplanation)
        .where(DecisionExplanation.decision_id == decision.id)
    )
    if existing >= MAX_PER_DECISION:
        raise HTTPException(
            status.HTTP_409_CONFLICT, detail="Explanation limit reached for this decision"
        )

    client, model = explainer
    try:
        state = run_explanation_workflow(client, model, decision)
    except ExplanationError as error:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, detail=str(error))

    result = state["result"]
    explanation = DecisionExplanation(
        decision_id=decision.id,
        model=model,
        content=result.explanation.model_dump(),
        fields_not_in_input=result.fields_not_in_input,
        attempts=state["attempts"],
        created_by=user.id,
    )
    db.add(explanation)
    log_action(db, user, "explanation.generated", explanation)
    db.commit()
    db.refresh(explanation)
    logger.info("User %s generated explanation %s", user.id, explanation.id)
    return explanation


@router.get("", response_model=list[ExplanationRead])
def list_explanations(
    decision_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[DecisionExplanation]:
    decision = find_decision(db, decision_id, user)
    query = (
        select(DecisionExplanation)
        .where(DecisionExplanation.decision_id == decision.id)
        .order_by(DecisionExplanation.created_at, DecisionExplanation.id)
    )
    return list(db.scalars(query))