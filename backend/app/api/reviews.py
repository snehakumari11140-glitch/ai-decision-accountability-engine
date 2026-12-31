import logging
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import exists, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.api.evidence import find_decision
from app.db.session import get_db
from app.models import Decision, PolicyEvaluation, Review, Role, User
from app.schemas.review import PendingReview, ReviewCreate, ReviewRead
from app.services.audit_log import log_action
from app.services.review_rules import NEEDS_REVIEW, refusal_reason, review_outcome

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Human review"])

def evaluation_to_review(db: Session, decision_id: uuid.UUID) -> PolicyEvaluation | None:
    """The saved evaluation with the most serious outcome needing a human."""
    query = select(PolicyEvaluation).where(PolicyEvaluation.decision_id == decision_id)
    evaluations = list(db.scalars(query))
    outcome = review_outcome(e.outcome for e in evaluations)
    return next((e for e in evaluations if e.outcome == outcome), None)


@router.get("/reviews/pending", response_model=list[PendingReview])
def list_pending_reviews(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0, le=1_000_000),
    user: User = Depends(require_roles(Role.ADMIN, Role.REVIEWER, Role.AUDITOR)),
    db: Session = Depends(get_db),
) -> list[PendingReview]:
    needs_review = exists().where(
        PolicyEvaluation.decision_id == Decision.id,
        PolicyEvaluation.outcome.in_(NEEDS_REVIEW),
    )
    reviewed = exists().where(Review.decision_id == Decision.id)
    query = (
        select(Decision)
        .where(Decision.organization_id == user.organization_id, needs_review, ~reviewed)
        .order_by(Decision.recorded_at, Decision.id)  # oldest first
        .limit(limit)
        .offset(offset)
    )
    return [
        PendingReview(outcome=evaluation_to_review(db, d.id).outcome, decision=d)
        for d in db.scalars(query)
    ]


@router.post(
    "/decisions/{decision_id}/review",
    response_model=ReviewRead,
    status_code=status.HTTP_201_CREATED,
)
def review_decision(
    decision_id: uuid.UUID,
    data: ReviewCreate,
    user: User = Depends(require_roles(Role.ADMIN, Role.REVIEWER)),
    db: Session = Depends(get_db),
) -> Review:
    decision = find_decision(db, decision_id, user)
    evaluation = evaluation_to_review(db, decision.id)
    is_own = decision.recorded_by == user.id
    refusal = refusal_reason(
        evaluation.outcome if evaluation else None,
        data.action,
        is_own,
        decision.output_data,
        data.override_output,
    )
    if refusal:
        code = status.HTTP_403_FORBIDDEN if is_own else status.HTTP_409_CONFLICT
        raise HTTPException(code, detail=refusal)

    # The original decision is never edited; the review is stored beside it.
    review = Review(
        **data.model_dump(),
        decision_id=decision.id,
        evaluation_id=evaluation.id,
        reviewer_id=user.id,
    )
    try:
        db.add(review)
        log_action(db, user, "review.submitted", review, action=review.action)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, detail="This decision was already reviewed")
    logger.info("User %s reviewed decision %s: %s", user.id, decision.id, review.action)
    return review


@router.get("/decisions/{decision_id}/review", response_model=ReviewRead)
def get_review(
    decision_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Review:
    decision = find_decision(db, decision_id, user)
    review = db.scalar(select(Review).where(Review.decision_id == decision.id))
    if review is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="No review yet")
    return review