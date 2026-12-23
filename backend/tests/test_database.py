import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import IntegrityError, OperationalError

from app.db.session import get_db
from app.main import app
from app.models import Organization

client = TestClient(app)


def test_organization_gets_defaults(db_session):
    organization = Organization(name="Acme Bank", slug="acme-bank")
    db_session.add(organization)
    db_session.commit()
    db_session.refresh(organization)

    assert organization.id is not None
    assert organization.is_active is True
    assert organization.created_at.tzinfo is not None


def test_duplicate_slug_is_rejected(db_session):
    db_session.add(Organization(name="First", slug="same"))
    db_session.commit()
    db_session.add(Organization(name="Second", slug="same"))

    with pytest.raises(IntegrityError):
        db_session.commit()


def test_invalid_slug_is_rejected(db_session):
    db_session.add(Organization(name="Bad Slug", slug="Not Valid!"))

    with pytest.raises(IntegrityError):
        db_session.commit()


def test_database_health_ok(db_session):
    app.dependency_overrides[get_db] = lambda: db_session
    try:
        response = client.get("/api/v1/health/db")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "reachable"}


def test_database_health_reports_outage():
    class BrokenSession:
        def execute(self, *args, **kwargs):
            raise OperationalError("SELECT 1", {}, Exception("connection refused"))

    app.dependency_overrides[get_db] = lambda: BrokenSession()
    try:
        response = client.get("/api/v1/health/db")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 503
    assert response.json() == {"detail": "Database unavailable"}