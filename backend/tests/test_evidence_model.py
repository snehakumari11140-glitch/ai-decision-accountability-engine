import pytest
from sqlalchemy.exc import IntegrityError

from app.models import Evidence
from app.models.evidence import fingerprint
from tests.test_decisions import record, setup_model


def make_evidence(client, evidence_type="note"):
    admin, model = setup_model(client)
    decision = record(client, admin, model).json()
    return Evidence(
        decision_id=decision["id"],
        title="Salary slip summary",
        evidence_type=evidence_type,
        content="Monthly income: 50000",
        content_sha256=fingerprint("Monthly income: 50000"),
        added_by=decision["recorded_by"],
    )


def test_fingerprint_matches_known_sha256():
    assert fingerprint("abc") == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"


def test_fingerprint_changes_when_content_changes():
    assert fingerprint("income: 50000") != fingerprint("income: 90000")


def test_evidence_can_be_stored(client, db_session):
    evidence = make_evidence(client)
    db_session.add(evidence)
    db_session.commit()

    assert db_session.get(Evidence, evidence.id).content_sha256 == fingerprint(evidence.content)


def test_unknown_evidence_type_is_rejected(client, db_session):
    db_session.add(make_evidence(client, evidence_type="rumour"))

    with pytest.raises(IntegrityError):
        db_session.commit()