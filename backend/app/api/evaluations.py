import logging
import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.api.evidence import find_decision
from app.db.session import get_db
from app.models import Policy, PolicyEvaluation, Role, User
from app.schemas.evaluation import EvaluationRead
from app.services.audit_log import log_action
from app.services.policy_engine import check_policy, overall_outcome

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/decisions/{decision_id}/evaluations", tags=["Evaluations"])


@router.post("", response_model=EvaluationRead, status_code=status.HTTP_201_CREATED)
def evaluate_decision(
    decision_id: uuid.UUID,
    user: User = Depends(require_roles(Role.ADMIN, Role.DEVELOPER)),
    db: Session = Depends(get_db),
) -> PolicyEvaluation:
    decision = find_decision(db, decision_id, user)
    policies = db.scalars(
        select(Policy)
        .where(
            Policy.organization_id == user.organization_id,
            Policy.decision_type == decision.decision_type,
            Policy.is_active,
        )
        .order_by(Policy.name)
    )
    results = [check_policy(policy, decision) for policy in policies]
    evaluation = PolicyEvaluation(
        decision_id=decision.id,
        outcome=overall_outcome(results),
        results=results,
        evaluated_by=user.id,
    )
    db.add(evaluation)
    log_action(db, user, "evaluation.completed", evaluation, outcome=evaluation.outcome)
    db.commit()
    db.refresh(evaluation)
    logger.info("Decision %s evaluated: %s", decision.id, evaluation.outcome)
    return evaluation


@router.get("", response_model=list[EvaluationRead])
def list_evaluations(
    decision_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[PolicyEvaluation]:
    decision = find_decision(db, decision_id, user)
    query = (
        select(PolicyEvaluation)
        .where(PolicyEvaluation.decision_id == decision.id)
        .order_by(PolicyEvaluation.created_at, PolicyEvaluation.id)
    )
    return list(db.scalars(query))