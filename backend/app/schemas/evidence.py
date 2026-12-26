import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.schemas.decision import short_text

EvidenceType = Literal["document", "data", "note"]


class EvidenceCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: short_text(200)
    evidence_type: EvidenceType
    content: short_text(20_000)


class EvidenceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    decision_id: uuid.UUID
    title: str
    evidence_type: EvidenceType
    content: str
    content_sha256: str
    fingerprint_matches: bool
    added_by: uuid.UUID
    created_at: datetime