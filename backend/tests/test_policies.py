from tests.test_auth import auth_header, register
from tests.test_users import add_reviewer

POLICY = {
    "name": "Large loans need approval",
    "decision_type": "loan_approval",
    "source": "input",
    "field_name": "loan_amount",
    "operator": "gt",
    "value": 1000000,
    "effect": "require_approval",
}


def setup_admin(client):
    register(client)
    return auth_header(client)


def create(client, headers, **changes):
    return client.post("/api/v1/policies", json={**POLICY, **changes}, headers=headers)


def test_admin_creates_and_lists_policy(client):
    admin = setup_admin(client)

    created = create(client, admin)
    listed = client.get("/api/v1/policies", headers=admin).json()

    assert created.status_code == 201
    assert created.json()["is_active"] is True
    assert [p["value"] for p in listed] == [1000000]


def test_duplicate_name_is_rejected(client):
    admin = setup_admin(client)
    create(client, admin)

    assert create(client, admin).status_code == 409


def test_invalid_rules_are_rejected(client):
    admin = setup_admin(client)

    for changes in (
        {"operator": "contains"},
        {"value": "a lot"},
        {"value": True},
        {"value": {"nested": 1}},
        {"field_name": None},
        {"source": "confidence"},
        {"effect": "delete_everything"},
    ):
        assert create(client, admin, **changes).status_code == 422, changes


def test_policy_can_be_switched_off_but_not_edited(client):
    admin = setup_admin(client)
    url = f"/api/v1/policies/{create(client, admin).json()['id']}"

    off = client.patch(url, json={"is_active": False}, headers=admin)
    edit = client.patch(url, json={"is_active": True, "value": 1}, headers=admin)

    assert off.json()["is_active"] is False
    assert edit.status_code == 422


def test_reviewer_can_read_but_not_change(client):
    admin, reviewer, _ = add_reviewer(client)
    url = f"/api/v1/policies/{create(client, admin).json()['id']}"

    assert create(client, reviewer, name="Mine").status_code == 403
    assert client.patch(url, json={"is_active": False}, headers=reviewer).status_code == 403
    assert client.get("/api/v1/policies", headers=reviewer).status_code == 200


def test_other_organization_is_isolated(client):
    admin = setup_admin(client)
    url = f"/api/v1/policies/{create(client, admin).json()['id']}"
    register(client, organization_name="Other", organization_slug="other", email="boss@other.com")
    outsider = auth_header(client, email="boss@other.com")

    assert client.get("/api/v1/policies", headers=outsider).json() == []
    assert client.patch(url, json={"is_active": False}, headers=outsider).status_code == 404