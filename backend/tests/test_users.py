from tests.test_auth import auth_header, register

REVIEWER = {
    "email": "reviewer@example.com",
    "full_name": "Ravi Reviewer",
    "password": "another-long-password",
    "role": "reviewer",
}


def add_reviewer(client):
    register(client)
    admin = auth_header(client)
    user = client.post("/api/v1/users", json=REVIEWER, headers=admin).json()
    reviewer = auth_header(client, email=REVIEWER["email"], password=REVIEWER["password"])
    return admin, reviewer, user


def test_admin_can_add_and_list_users(client):
    admin, _, _ = add_reviewer(client)

    response = client.get("/api/v1/users", headers=admin)

    assert [u["role"] for u in response.json()] == ["admin", "reviewer"]


def test_reviewer_cannot_manage_users(client):
    _, reviewer, _ = add_reviewer(client)

    assert client.get("/api/v1/users", headers=reviewer).status_code == 403
    assert client.post("/api/v1/users", json=REVIEWER, headers=reviewer).status_code == 403


def test_deactivated_user_loses_access_immediately(client):
    admin, reviewer, user = add_reviewer(client)

    client.patch(f"/api/v1/users/{user['id']}", json={"is_active": False}, headers=admin)

    assert client.get("/api/v1/auth/me", headers=reviewer).status_code == 401


def test_admin_cannot_change_own_account(client):
    register(client)
    admin = auth_header(client)
    my_id = client.get("/api/v1/auth/me", headers=admin).json()["id"]

    response = client.patch(f"/api/v1/users/{my_id}", json={"role": "auditor"}, headers=admin)

    assert response.status_code == 400


def test_other_organizations_are_isolated(client):
    _, _, user = add_reviewer(client)
    register(client, organization_name="Other", organization_slug="other", email="boss@other.com")
    outsider = auth_header(client, email="boss@other.com")

    listed = client.get("/api/v1/users", headers=outsider).json()
    patched = client.patch(
        f"/api/v1/users/{user['id']}", json={"is_active": False}, headers=outsider
    )

    assert [u["email"] for u in listed] == ["boss@other.com"]
    assert patched.status_code == 404