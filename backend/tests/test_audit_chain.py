import uuid

import pytest
from sqlalchemy import delete, select

from app.models import AuditEvent
from app.services.audit_chain import GENESIS_HASH, append_event, compute_hash, find_problem
from tests.test_auth import register


@pytest.fixture
def chain(client, db_session):
    """Three audit entries for one organization, read back from the database."""
    admin = register(client).json()
    db_session.execute(delete(AuditEvent))  # start from an empty chain
    for number in (1, 2, 3):
        append_event(
            db_session,
            organization_id=uuid.UUID(admin["organization_id"]),
            event_type="decision.recorded",
            entity_id=uuid.uuid4(),
            actor_id=uuid.UUID(admin["id"]),
            payload={"number": number, "amount": 1e20, "note": "₹15 lakh"},
        )
    db_session.commit()
    db_session.expire_all()
    return list(db_session.scalars(select(AuditEvent).order_by(AuditEvent.sequence)))


def test_entries_are_linked_and_verify(chain):
    assert [e.sequence for e in chain] == [1, 2, 3]
    assert chain[0].previous_hash == GENESIS_HASH
    assert chain[1].previous_hash == chain[0].entry_hash
    assert find_problem(chain) is None


def test_empty_chain_is_consistent():
    assert find_problem([]) is None


def test_edited_payload_is_detected(chain):
    chain[1].payload = chain[1].payload.replace('"number":2', '"number":200')

    assert find_problem(chain) == "Entry 2 was changed after it was written"


def test_recomputing_one_hash_still_breaks_the_next_link(chain):
    chain[1].payload = "{}"
    chain[1].entry_hash = compute_hash(chain[1])

    assert find_problem(chain) == "Entry 3 is not linked to the entry before it"


def test_removed_entry_is_detected(chain):
    assert find_problem([chain[0], chain[2]]) == "Entry 2 is missing or out of order"


def test_removing_the_newest_entry_is_not_detected(chain):
    # A known limit of a hash chain on its own; checkpoints will address it.
    assert find_problem(chain[:2]) is None