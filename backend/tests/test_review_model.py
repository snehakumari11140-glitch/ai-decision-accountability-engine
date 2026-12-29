import pytest
from sqlalchemy.exc import IntegrityError

from app.models import Review
from tests.test_auth import auth_header
from tests.test_decisions import record, setup_model
from tests.test_policies import create


def make_review(client, **changes):
    admin, model = setup_model(client)
    create(client, admin)
    decision = record(client, admin, model, input_data={"loan_amount": 1500000}).json()
    url = f"/api/v1/decisions/{decision['id']}/evaluations"
    evaluation = client.post(url, headers=admin).json()
    values = {
        "decision_id": decision["id"],
        "evaluation_id": evaluation["id"],
        "action": "approve",
        "reason": "Checked the income documents",
        "reviewer_id": decision["recorded_by"],
    }
    return Review(**{**values, **changes})


def test_review_can_be_stored(client, db_session):
    review = make_review(client)
    db_session.add(review)
    db_session.commit()

    assert db_session.get(Review, review.id).override_output is None


@pytest.mark.parametrize(
    "changes",
    [
        {"action": "ignore"},
        {"action": "override"},
        {"override_output": {"result": "rejected"}},
    ],
)
def test_database_rejects_inconsistent_reviews(client, db_session, changes):
    db_session.add(make_review(client, **changes))

    with pytest.raises(IntegrityError):
        db_session.commit()


def test_only_one_review_per_decision(client, db_session):
    first = make_review(client)
    db_session.add(first)
    db_session.commit()
    db_session.add(
        Review(
            decision_id=first.decision_id,
            evaluation_id=first.evaluation_id,
            action="reject",
            reason="Second opinion on this case",
            reviewer_id=first.reviewer_id,
        )
    )

    with pytest.raises(IntegrityError):
        db_session.commit()