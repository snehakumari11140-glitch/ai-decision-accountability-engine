import uuid

from sqlalchemy import delete

from app.models import AuditEvent, Decision, User
from tests.test_auth import auth_header, register
from tests.test_decisions import record
from tests.test_reviews_api import review, setup_flagged
from tests.test_users import add_reviewer

EVENTS = "/api/v1/audit/events"
VERIFY = "/api/v1/audit/verify"


def verify(client, headers):
    return client.get(VERIFY, headers=headers).json()


def event_types(client, headers):
    events = client.get(EVENTS, params={"limit": 100}, headers=headers).json()
    return [event["event_type"] for event in reversed(events)]  # oldest first


def test_every_action_is_logged_and_verifies(client):
    admin, reviewer, decision, policy = setup_flagged(client)
    review(client, reviewer, decision)
    client.post(
        f"/api/v1/decisions/{decision['id']}/evidence",
        json={"title": "Payslip", "evidence_type": "document", "content": "Salary slip"},
        headers=admin,
    )
    client.patch(f"/api/v1/policies/{policy['id']}", json={"is_active": False}, headers=admin)

    result = verify(client, admin)

    assert event_types(client, admin) == [
        "user.registered",
        "user.created",
        "model_version.registered",
        "policy.created",
        "decision.recorded",
        "evaluation.completed",
        "review.submitted",
        "evidence.added",
        "policy.switched",
    ]
    assert result["valid"] is True, result["problem"]
    assert result["entries_checked"] == 9
    assert result["decisions_without_audit_entry"] == 0


def test_changing_a_role_is_logged_and_keeps_the_chain_valid(client):
    admin, _, user = add_reviewer(client)

    client.patch(f"/api/v1/users/{user['id']}", json={"role": "auditor"}, headers=admin)

    assert event_types(client, admin)[-1] == "user.updated"
    assert verify(client, admin)["valid"] is True


def test_rejected_request_adds_no_entry(client):
    admin, _, _ = add_reviewer(client)
    before = event_types(client, admin)

    assert register(client).status_code == 409

    assert event_types(client, admin) == before


def test_edited_decision_is_detected(client, db_session):
    admin, _, decision, _ = setup_flagged(client)
    stored = db_session.get(Decision, uuid.UUID(decision["id"]))
    stored.output_data = {"result": "rejected"}
    db_session.commit()

    result = verify(client, admin)

    assert result["valid"] is False
    assert "decision" in result["problem"]


def test_edited_user_email_is_detected(client, db_session):
    admin, _, user = add_reviewer(client)
    db_session.get(User, uuid.UUID(user["id"])).email = "changed@example.com"
    db_session.commit()

    assert verify(client, admin)["valid"] is False


def test_records_without_entries_are_counted(client, db_session):
    admin, _, decision, _ = setup_flagged(client)
    db_session.execute(delete(AuditEvent))  # like records made before logging existed
    db_session.commit()

    result = verify(client, admin)

    assert result["entries_checked"] == 0
    assert result["decisions_without_audit_entry"] == 1


def test_only_admin_and_auditor_can_read_the_log(client):
    admin, reviewer, _ = add_reviewer(client)

    for url in (EVENTS, VERIFY):
        assert client.get(url, headers=admin).status_code == 200
        assert client.get(url, headers=reviewer).status_code == 403
        assert client.get(url).status_code == 401


def test_organizations_see_only_their_own_entries(client):
    add_reviewer(client)
    register(client, organization_name="Other", organization_slug="other", email="boss@other.com")
    outsider = auth_header(client, email="boss@other.com")

    assert event_types(client, outsider) == ["user.registered"]
    assert verify(client, outsider)["entries_checked"] == 1