from app.models import User

REGISTRATION = {
    "organization_name": "Acme Bank",
    "organization_slug": "acme-bank",
    "email": "Admin@Example.com",
    "full_name": "Asha Admin",
    "password": "correct-horse-battery",
}


def register(client, **changes):
    return client.post("/api/v1/auth/register", json={**REGISTRATION, **changes})


def login(client, email="admin@example.com", password="correct-horse-battery"):
    return client.post("/api/v1/auth/login", data={"username": email, "password": password})


def auth_header(client, **credentials):
    return {"Authorization": f"Bearer {login(client, **credentials).json()['access_token']}"}


def test_register_creates_admin_and_hides_password(client, db_session):
    response = register(client)

    assert response.status_code == 201
    assert response.json()["role"] == "admin"
    assert response.json()["email"] == "admin@example.com"
    assert "password" not in response.text
    stored = db_session.get(User, response.json()["id"])
    assert stored.password_hash.startswith("$argon2")


def test_duplicate_registration_is_rejected(client):
    register(client)

    assert register(client).status_code == 409


def test_short_password_is_rejected_without_echo(client):
    response = register(client, password="tiny-pw")

    assert response.status_code == 422
    assert "tiny-pw" not in response.text


def test_login_and_read_own_profile(client):
    register(client)

    response = client.get("/api/v1/auth/me", headers=auth_header(client))

    assert response.status_code == 200
    assert response.json()["email"] == "admin@example.com"


def test_wrong_password_and_unknown_email_look_the_same(client):
    register(client)

    wrong = login(client, password="wrong-password-123")
    unknown = login(client, email="nobody@example.com")

    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_missing_or_bad_token_is_rejected(client):
    assert client.get("/api/v1/auth/me").status_code == 401
    bad = {"Authorization": "Bearer not-a-token"}
    assert client.get("/api/v1/auth/me", headers=bad).status_code == 401