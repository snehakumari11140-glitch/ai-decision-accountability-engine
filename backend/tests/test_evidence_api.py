from app.models import Evidence
from tests.test_auth import auth_header, register
from tests.test_decisions import MODEL, record, setup_model
from tests.test_users import add_reviewer

EVIDENCE = {
    "title": "Salary slip summary",
    "evidence_type": "note",
    "content": "Monthly income: 50000",
}


def evidence_url(decision):
    return f"/api/v1/decisions/{decision['id']}/evidence"


def setup_decision(client):
    admin, model = setup_model(client)
    return admin, record(client, admin, model).json()


def test_add_and_list_evidence(client):
    admin, decision = setup_decision(client)

    created = client.post(evidence_url(decision), json=EVIDENCE, headers=admin)
    listed = client.get(evidence_url(decision), headers=admin)

    assert created.status_code == 201
    assert len(created.json()["content_sha256"]) == 64
    assert created.json()["fingerprint_matches"] is True
    assert [item["id"] for item in listed.json()] == [created.json()["id"]]


def test_invalid_evidence_is_rejected(client):
    admin, decision = setup_decision(client)

    for changes in (
        {"evidence_type": "rumour"},
        {"content": "   "},
        {"content": "x" * 20_001},
        {"content_sha256": "0" * 64},
    ):
        response = client.post(
            evidence_url(decision), json={**EVIDENCE, **changes}, headers=admin
        )
        assert response.status_code == 422, changes


def test_changed_content_is_detected(client, db_session):
    admin, decision = setup_decision(client)
    created = client.post(evidence_url(decision), json=EVIDENCE, headers=admin).json()

    # Simulate someone editing the database directly.
    stored = db_session.get(Evidence, created["id"])
    stored.content = "Monthly income: 90000"
    db_session.commit()

    listed = client.get(evidence_url(decision), headers=admin).json()
    assert listed[0]["fingerprint_matches"] is False


def test_reviewer_can_read_but_not_add(client):
    admin, reviewer, _ = add_reviewer(client)
    model = client.post("/api/v1/model-versions", json=MODEL, headers=admin).json()
    decision = record(client, admin, model).json()

    added = client.post(evidence_url(decision), json=EVIDENCE, headers=reviewer)

    assert added.status_code == 403
    assert client.get(evidence_url(decision), headers=reviewer).status_code == 200


def test_other_organization_cannot_use_evidence(client):
    _, decision = setup_decision(client)
    register(client, organization_name="Other", organization_slug="other", email="boss@other.com")
    outsider = auth_header(client, email="boss@other.com")

    added = client.post(evidence_url(decision), json=EVIDENCE, headers=outsider)

    assert added.status_code == 404
    assert client.get(evidence_url(decision), headers=outsider).status_code == 404


def test_evidence_requires_login(client):
    _, decision = setup_decision(client)

    assert client.get(evidence_url(decision)).status_code == 401