from types import SimpleNamespace

import pytest
from sqlalchemy import delete, select

from app.api import checkpoints
from app.api.checkpoints import get_store
from app.main import app
from app.models import AuditEvent
from app.services.audit_chain import GENESIS_HASH, compute_hash
from app.services.checkpoints import Checkpoint, CheckpointError
from tests.test_auth import auth_header, register
from tests.test_users import add_reviewer

URL = "/api/v1/audit/checkpoints"


class FakeStore:
    """Behaves like the contract, without needing a blockchain node."""

    def __init__(self):
        self.saved, self.broken = {}, False

    def read(self, organization_id):
        if self.broken:
            raise CheckpointError("Cannot read from the blockchain")
        return list(self.saved.get(organization_id, []))

    def write(self, organization_id, sequence, entry_hash):
        entry = Checkpoint(sequence, 1_800_000_000, entry_hash)
        self.saved.setdefault(organization_id, []).append(entry)
        return "0xabc"


@pytest.fixture
def store(client):
    fake = FakeStore()
    app.dependency_overrides[get_store] = lambda: fake
    return fake


def test_checkpoint_is_saved_and_matches(client, store):
    admin, _, _ = add_reviewer(client)

    created = client.post(URL, headers=admin)
    report = client.get(URL, headers=admin).json()

    assert created.status_code == 201
    assert created.json()["sequence"] == 2
    assert report["valid"] is True
    assert report["checkpoints"][0]["matches"] is True


def test_nothing_new_is_not_saved_twice(client, store):
    admin, _, _ = add_reviewer(client)
    client.post(URL, headers=admin)

    assert client.post(URL, headers=admin).status_code == 409


def test_removing_newest_entries_is_detected(client, store, db_session):
    admin, _, _ = add_reviewer(client)
    client.post(URL, headers=admin)
    db_session.execute(delete(AuditEvent).where(AuditEvent.sequence == 2))
    db_session.commit()

    chain = client.get("/api/v1/audit/verify", headers=admin).json()
    report = client.get(URL, headers=admin).json()

    assert chain["valid"] is True  # the chain alone cannot tell
    assert report["valid"] is False
    assert client.post(URL, headers=admin).status_code == 409


def test_rebuilt_chain_is_detected(client, store, db_session):
    admin, _, _ = add_reviewer(client)
    client.post(URL, headers=admin)
    events = list(db_session.scalars(select(AuditEvent).order_by(AuditEvent.sequence)))
    events[1].payload = events[1].payload.replace('"reviewer"', '"auditor"')
    previous = GENESIS_HASH
    for event in events:
        event.previous_hash = previous
        event.entry_hash = previous = compute_hash(event)
    db_session.commit()

    chain = client.get("/api/v1/audit/verify", headers=admin).json()
    report = client.get(URL, headers=admin).json()

    assert chain["valid"] is True
    assert report["valid"] is False


def test_no_checkpoints_is_not_reported_as_valid(client, store):
    admin, _, _ = add_reviewer(client)

    assert client.get(URL, headers=admin).json()["valid"] is None


def test_roles_and_organizations(client, store):
    admin, reviewer, _ = add_reviewer(client)
    client.post(URL, headers=admin)
    register(client, organization_name="Other", organization_slug="other", email="boss@other.com")
    outsider = auth_header(client, email="boss@other.com")

    assert client.get(URL, headers=reviewer).status_code == 403
    assert client.post(URL, headers=reviewer).status_code == 403
    assert client.get(URL).status_code == 401
    assert client.get(URL, headers=outsider).json()["checkpoints"] == []


def test_unreachable_blockchain_returns_502(client, store):
    admin, _, _ = add_reviewer(client)
    store.broken = True

    assert client.get(URL, headers=admin).status_code == 502


def test_missing_configuration_returns_503(client, monkeypatch):
    admin, _, _ = add_reviewer(client)
    empty = SimpleNamespace(chain_rpc_url=None, checkpoint_contract_address=None)
    monkeypatch.setattr(checkpoints, "get_settings", lambda: empty)

    assert client.get(URL, headers=admin).status_code == 503