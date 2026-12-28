from tests.test_auth import auth_header, register
from tests.test_decisions import MODEL, record, setup_model
from tests.test_policies import create
from tests.test_users import add_reviewer

LARGE_LOAN = {"loan_amount": 1500000}


def evaluations_url(decision):
    return f"/api/v1/decisions/{decision['id']}/evaluations"


def setup_decision(client, input_data=LARGE_LOAN):
    admin, model = setup_model(client)
    decision = record(client, admin, model, input_data=input_data).json()
    return admin, decision


def test_matching_policy_requires_approval(client):
    admin, decision = setup_decision(client)
    create(client, admin)

    response = client.post(evaluations_url(decision), headers=admin)

    assert response.status_code == 201
    assert response.json()["outcome"] == "approval_required"
    assert response.json()["results"][0]["actual"] == 1500000


def test_no_policies_is_not_reported_as_passed(client):
    admin, decision = setup_decision(client)

    response = client.post(evaluations_url(decision), headers=admin)

    assert response.json()["outcome"] == "no_policies"


def test_missing_field_is_indeterminate(client):
    admin, decision = setup_decision(client, input_data={"income": 50000})
    create(client, admin)

    response = client.post(evaluations_url(decision), headers=admin)

    assert response.json()["outcome"] == "indeterminate"


def test_only_matching_decision_type_is_checked(client):
    admin, decision = setup_decision(client)
    create(client, admin, decision_type="fraud_check")

    response = client.post(evaluations_url(decision), headers=admin)

    assert response.json()["outcome"] == "no_policies"


def test_history_is_kept_when_a_policy_is_switched_off(client):
    admin, decision = setup_decision(client)
    policy = create(client, admin).json()
    client.post(evaluations_url(decision), headers=admin)

    client.patch(f"/api/v1/policies/{policy['id']}", json={"is_active": False}, headers=admin)
    client.post(evaluations_url(decision), headers=admin)
    history = client.get(evaluations_url(decision), headers=admin).json()

    # Both rows are created in one test transaction, so do not rely on their order.
    assert sorted(item["outcome"] for item in history) == ["approval_required", "no_policies"]


def test_reviewer_can_read_but_not_evaluate(client):
    admin, reviewer, _ = add_reviewer(client)
    model = client.post("/api/v1/model-versions", json=MODEL, headers=admin).json()
    decision = record(client, admin, model).json()

    assert client.post(evaluations_url(decision), headers=reviewer).status_code == 403
    assert client.get(evaluations_url(decision), headers=reviewer).status_code == 200


def test_other_organization_is_blocked(client):
    _, decision = setup_decision(client)
    register(client, organization_name="Other", organization_slug="other", email="boss@other.com")
    outsider = auth_header(client, email="boss@other.com")

    assert client.post(evaluations_url(decision), headers=outsider).status_code == 404
    assert client.get(evaluations_url(decision), headers=outsider).status_code == 404


def test_evaluation_requires_login(client):
    _, decision = setup_decision(client)

    assert client.post(evaluations_url(decision)).status_code == 401