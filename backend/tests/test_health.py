from datetime import datetime

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_returns_ok():
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["service"]
    assert body["version"]


def test_health_timestamp_is_utc():
    body = client.get("/api/v1/health").json()

    timestamp = datetime.fromisoformat(body["timestamp"])
    assert timestamp.utcoffset().total_seconds() == 0


def test_unknown_route_returns_404():
    response = client.get("/api/v1/does-not-exist")

    assert response.status_code == 404