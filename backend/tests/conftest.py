import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app import models  # noqa: F401  (registers the tables on Base)


@pytest.fixture(scope="session")
def test_engine():
    secret = get_settings().test_database_url
    if secret is None:
        pytest.fail("TEST_DATABASE_URL is not set in backend/.env")

    url = make_url(secret.get_secret_value())
    # The tables are dropped afterwards, so refuse anything but a test database.
    if not (url.database or "").endswith("_test"):
        pytest.fail("TEST_DATABASE_URL must point to a database ending in _test")

    engine = create_engine(url)
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def db_session(test_engine):
    """A session whose changes are rolled back after each test."""
    with test_engine.connect() as connection:
        transaction = connection.begin()
        with Session(bind=connection, join_transaction_mode="create_savepoint") as session:
            yield session
        transaction.rollback()


@pytest.fixture
def client(db_session):
    """An API client that uses the rolled-back test session."""
    app.dependency_overrides[get_db] = lambda: db_session
    yield TestClient(app)
    app.dependency_overrides.clear()