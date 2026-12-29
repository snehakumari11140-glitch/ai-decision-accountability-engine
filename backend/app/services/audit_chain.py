"""A SHA-256 hash chain: each entry's hash covers the hash of the entry before it."""

import hashlib
import json
import uuid
from collections.abc import Iterable
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import AuditEvent, Organization

GENESIS_HASH = "0" * 64  # "previous hash" of the very first entry


def canonical_json(data: dict[str, Any]) -> str:
    """The same data must always produce the same text, or hashes would differ."""
    return json.dumps(
        data, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    )


def compute_hash(event: AuditEvent) -> str:
    content = {
        "organization_id": str(event.organization_id),
        "sequence": event.sequence,
        "event_type": event.event_type,
        "entity_id": str(event.entity_id),
        "actor_id": str(event.actor_id),
        "payload": event.payload,
        "created_at": event.created_at.astimezone(timezone.utc).isoformat(),
        "previous_hash": event.previous_hash,
    }
    return hashlib.sha256(canonical_json(content).encode("utf-8")).hexdigest()


def append_event(
    db: Session,
    *,
    organization_id: uuid.UUID,
    event_type: str,
    entity_id: uuid.UUID,
    actor_id: uuid.UUID,
    payload: dict[str, Any],
) -> AuditEvent:
    """Add the next entry. The caller commits, together with the action it records."""
    # Make other writers for this organization wait, so the chain cannot fork.
    db.execute(
        select(Organization.id)
        .where(Organization.id == organization_id)
        .with_for_update(key_share=True)
    )
    last = db.scalar(
        select(AuditEvent)
        .where(AuditEvent.organization_id == organization_id)
        .order_by(AuditEvent.sequence.desc())
        .limit(1)
    )
    event = AuditEvent(
        organization_id=organization_id,
        sequence=last.sequence + 1 if last else 1,
        event_type=event_type,
        entity_id=entity_id,
        actor_id=actor_id,
        payload=canonical_json(payload),
        created_at=datetime.now(timezone.utc),
        previous_hash=last.entry_hash if last else GENESIS_HASH,
    )
    event.entry_hash = compute_hash(event)
    db.add(event)
    db.flush()
    return event


def find_problem(events: Iterable[AuditEvent]) -> str | None:
    """Check one organization's entries, given in sequence order.

    Returns None if consistent. This cannot notice that the newest entries were
    removed, or that someone rebuilt the whole chain; that needs a checkpoint
    kept somewhere else.
    """
    previous_hash = GENESIS_HASH
    for position, event in enumerate(events, start=1):
        if event.sequence != position:
            return f"Entry {position} is missing or out of order"
        if event.previous_hash != previous_hash:
            return f"Entry {position} is not linked to the entry before it"
        if event.entry_hash != compute_hash(event):
            return f"Entry {position} was changed after it was written"
        previous_hash = event.entry_hash
    return None