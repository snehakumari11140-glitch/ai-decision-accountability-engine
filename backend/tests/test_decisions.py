from datetime import datetime, timedelta, timezone

from tests.test_auth import auth_header, register
from tests.test_users import add_reviewer

MODEL = {"model_name": "loan-scorer", "version": "1.0.0", "provider": "in-house"}


def setup_model(client):
    register(client)
    admin = auth_header(client)
    model = client.post("/api/v1/model-versions", json=MODEL, headers=admin).json()
    return admin, model


def decision_body(model, **changes):
    body = {
        "external_id": "APP-1001",
        "model_version_id": model["id"],
        "decision_type": "loan_approval",
        "input_data": {"income": 50000, "credit_score": 710},
        "output_data": {"result": "approved"},
        "confidence": 0.87,
        "reported_explanation": "Credit score above threshold",
        "decided_at": "2026-01-15T10:30:00+05:30",
    }
    return {**body, **changes}


def record(client, headers, model, **changes):
    return client.post("/api/v1/decisions", json=decision_body(model, **changes), headers=headers)


def test_record_and_read_back(client):
    admin, model = setup_model(client)

    created = record(client, admin, model)
    fetched = client.get(f"/api/v1/decisions/{created.json()['id']}", headers=admin)

    assert created.status_code == 201
    assert fetched.json()["input_data"] == {"income": 50000, "credit_score": 710}
    assert fetched.json()["model_version"]["version"] == "1.0.0"


def test_duplicate_model_version_and_external_id_are_rejected(client):
    admin, model = setup_model(client)
    record(client, admin, model)

    again = client.post("/api/v1/model-versions", json=MODEL, headers=admin)

    assert again.status_code == 409
    assert record(client, admin, model).status_code == 409


def test_invalid_input_is_rejected(client):
    admin, model = setup_model(client)
    future = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()

    for changes in (
        {"confidence": 1.5},
        {"input_data": {}},
        {"input_data": {"note": "bad\x00value"}},
        {"input_data": {"blob": "x" * 60_000}},
        {"decided_at": future},
        {"decided_at": "2026-01-15T10:30:00"},
        {"recorded_by": "someone-else"},
    ):
        assert record(client, admin, model, **changes).status_code == 422, changes


def test_list_filters_and_paginates(client):
    admin, model = setup_model(client)
    record(client, admin, model)
    record(client, admin, model, external_id="APP-1002")
    record(client, admin, model, external_id="APP-1003", decision_type="fraud_check")

    page = client.get(
        "/api/v1/decisions?decision_type=loan_approval&limit=1", headers=admin
    ).json()

    assert page["total"] == 2
    assert len(page["items"]) == 1


def test_reviewer_can_read_but_not_record(client):
    admin, reviewer, _ = add_reviewer(client)
    model = client.post("/api/v1/model-versions", json=MODEL, headers=admin).json()

    assert record(client, reviewer, model).status_code == 403
    assert client.get("/api/v1/decisions", headers=reviewer).status_code == 200


def test_other_organization_cannot_see_or_use_data(client):
    admin, model = setup_model(client)
    decision = record(client, admin, model).json()
    register(client, organization_name="Other", organization_slug="other", email="boss@other.com")
    outsider = auth_header(client, email="boss@other.com")

    assert client.get("/api/v1/decisions", headers=outsider).json()["total"] == 0
    hidden = client.get(f"/api/v1/decisions/{decision['id']}", headers=outsider)
    assert hidden.status_code == 404
    assert record(client, outsider, model).status_code == 404