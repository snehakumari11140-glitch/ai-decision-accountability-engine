import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class AuditEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    sequence: int
    event_type: str
    entity_id: uuid.UUID
    actor_id: uuid.UUID
    payload: str
    created_at: datetime
    previous_hash: str
    entry_hash: str


class AuditVerification(BaseModel):
    valid: bool
    problem: str | None
    entries_checked: int
    latest_hash: str | None
    decisions_without_audit_entry: int