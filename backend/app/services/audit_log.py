"""Record actions in the audit chain, and check records against what was logged."""

import hashlib
import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import (
    AuditEvent,
    Decision,
    DecisionExplanation,
    Evidence,
    ModelVersion,
    Policy,
    PolicyEvaluation,
    Review,
    User,
)
from app.services.audit_chain import append_event, canonical_json, find_problem

# For each kind of record: the model and the columns that must never change.
TRACKED = {
    "user": (  # role and is_active are left out because admins may change them
        User,
        ("organization_id", "email", "full_name", "created_at"),
    ),
    "model_version": (
        ModelVersion,
        ("organization_id", "model_name", "version", "provider", "description",
         "created_by", "created_at"),
    ),
    "decision": (
        Decision,
        ("organization_id", "model_version_id", "external_id", "decision_type",
         "input_data", "output_data", "confidence", "reported_explanation",
         "decided_at", "recorded_at", "recorded_by"),
    ),
    "evidence": (
        Evidence,
        ("decision_id", "title", "evidence_type", "content", "content_sha256",
         "added_by", "created_at"),
    ),
    "policy": (  # is_active is left out because admins may switch it
        Policy,
        ("organization_id", "name", "decision_type", "source", "field_name",
         "operator", "value", "effect", "created_by", "created_at"),
    ),
    "evaluation": (
        PolicyEvaluation,
        ("decision_id", "outcome", "results", "evaluated_by", "created_at"),
    ),
    "explanation": (
        DecisionExplanation,
        ("decision_id", "model", "content", "fields_not_in_input", "attempts",
         "created_by", "created_at"),
    ),
    "review": (
        Review,
        ("decision_id", "evaluation_id", "action", "reason", "override_output",
         "reviewer_id", "created_at"),
    ),
}


def plain(value: Any) -> Any:
    if isinstance(value, uuid.UUID):
        return str(value)
    if isinstance(value, datetime):
        return value.astimezone(timezone.utc).isoformat()
    return value


def record_hash(kind: str, record: Any) -> str:
    columns = TRACKED[kind][1]
    data = {name: plain(getattr(record, name)) for name in columns}
    return hashlib.sha256(canonical_json(data).encode("utf-8")).hexdigest()


def log_action(
    db: Session, user: User, event_type: str, record: Any, **details: Any
) -> None:
    """Add an audit entry for a record. Call before commit so both save together."""
    kind = event_type.split(".")[0]
    db.flush()
    db.refresh(record)  # hash the values exactly as PostgreSQL stored them
    append_event(
        db,
        organization_id=user.organization_id,
        event_type=event_type,
        entity_id=record.id,
        actor_id=user.id,
        payload={"record_hash": record_hash(kind, record), **details},
    )


def verify_organization(db: Session, organization_id: uuid.UUID) -> dict[str, Any]:
    events = list(
        db.scalars(
            select(AuditEvent)
            .where(AuditEvent.organization_id == organization_id)
            .order_by(AuditEvent.sequence)
            .execution_options(populate_existing=True)
        )
    )
    problem = find_problem(events)
    if problem is None:
        problem = find_changed_record(db, events)

    logged = select(AuditEvent.entity_id).where(
        AuditEvent.organization_id == organization_id
    )
    unlogged = db.scalar(
        select(func.count())
        .select_from(Decision)
        .where(Decision.organization_id == organization_id, Decision.id.not_in(logged))
    )
    return {
        "valid": problem is None,
        "problem": problem,
        "entries_checked": len(events),
        "latest_hash": events[-1].entry_hash if events else None,
        "decisions_without_audit_entry": unlogged,
    }


def find_changed_record(db: Session, events: list[AuditEvent]) -> str | None:
    """Compare each logged record with what the database holds now."""
    for event in events:
        kind = event.event_type.split(".")[0]
        record = db.get(TRACKED[kind][0], event.entity_id, populate_existing=True)
        if record is None:
            return f"The {kind} in entry {event.sequence} has been deleted"
        if f'"record_hash":"{record_hash(kind, record)}"' not in event.payload:
            return f"The {kind} in entry {event.sequence} differs from what was logged"
    return None