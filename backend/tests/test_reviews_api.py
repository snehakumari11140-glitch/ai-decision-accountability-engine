from tests.test_auth import auth_header, register
from tests.test_decisions import MODEL, record
from tests.test_policies import create
from tests.test_users import add_reviewer

REASON = "Checked the income documents"
PENDING = "/api/v1/reviews/pending"


def setup_flagged(client, effect="require_approval"):
    """An admin records a flagged decision; a separate reviewer can act on it."""
    admin, reviewer, _ = add_reviewer(client)
    model = client.post("/api/v1/model-versions", json=MODEL, headers=admin).json()
    policy = create(client, admin, effect=effect).json()
    decision = record(client, admin, model, input_data={"loan_amount": 1500000}).json()
    client.post(f"/api/v1/decisions/{decision['id']}/evaluations", headers=admin)
    return admin, reviewer, decision, policy


def review(client, headers, decision, **changes):
    body = {"action": "approve", "reason": REASON, **changes}
    return client.post(f"/api/v1/decisions/{decision['id']}/review", json=body, headers=headers)


def test_reviewer_approves_and_queue_empties(client):
    admin, reviewer, decision, _ = setup_flagged(client)
    before = client.get(PENDING, headers=reviewer).json()

    response = review(client, reviewer, decision)

    assert [item["decision"]["id"] for item in before] == [decision["id"]]
    assert response.status_code == 201
    assert client.get(PENDING, headers=reviewer).json() == []
    stored = client.get(f"/api/v1/decisions/{decision['id']}/review", headers=admin)
    assert stored.json()["action"] == "approve"


def test_override_keeps_the_original_decision(client):
    admin, reviewer, decision, _ = setup_flagged(client)

    response = review(
        client, reviewer, decision, action="override", override_output={"result": "rejected"}
    )
    original = client.get(f"/api/v1/decisions/{decision['id']}", headers=admin).json()

    assert response.json()["override_output"] == {"result": "rejected"}
    assert original["output_data"] == {"result": "approved"}


def test_invalid_reviews_are_rejected(client):
    _, reviewer, decision, _ = setup_flagged(client)

    for changes in (
        {"reason": "ok"},
        {"action": "ignore"},
        {"action": "override"},
        {"override_output": {"result": "rejected"}},
    ):
        assert review(client, reviewer, decision, **changes).status_code == 422, changes
    same = review(
        client, reviewer, decision, action="override", override_output=decision["output_data"]
    )
    assert same.status_code == 409


def test_cannot_review_own_recording(client):
    admin, _, decision, _ = setup_flagged(client)

    assert review(client, admin, decision).status_code == 403


def test_a_decision_is_reviewed_only_once(client):
    _, reviewer, decision, _ = setup_flagged(client)
    review(client, reviewer, decision)

    assert review(client, reviewer, decision, action="reject").status_code == 409


def test_violation_cannot_be_approved(client):
    _, reviewer, decision, _ = setup_flagged(client, effect="violation")

    assert review(client, reviewer, decision).status_code == 409
    assert review(client, reviewer, decision, action="reject").status_code == 201


def test_disabling_the_policy_does_not_clear_the_queue(client):
    admin, reviewer, decision, policy = setup_flagged(client)
    client.patch(f"/api/v1/policies/{policy['id']}", json={"is_active": False}, headers=admin)
    client.post(f"/api/v1/decisions/{decision['id']}/evaluations", headers=admin)

    assert len(client.get(PENDING, headers=reviewer).json()) == 1


def test_unevaluated_decision_is_not_reviewable(client):
    admin, reviewer, _ = add_reviewer(client)
    model = client.post("/api/v1/model-versions", json=MODEL, headers=admin).json()
    decision = record(client, admin, model).json()

    assert review(client, reviewer, decision).status_code == 409


def test_other_organization_is_blocked(client):
    _, _, decision, _ = setup_flagged(client)
    register(client, organization_name="Other", organization_slug="other", email="boss@other.com")
    outsider = auth_header(client, email="boss@other.com")

    assert client.get(PENDING, headers=outsider).json() == []
    assert review(client, outsider, decision).status_code == 404