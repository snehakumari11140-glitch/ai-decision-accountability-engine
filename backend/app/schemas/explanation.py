import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class Factor(BaseModel):
    model_config = ConfigDict(extra="forbid")

    field: str
    relevance: str


class Explanation(BaseModel):
    """The exact shape the AI must answer in."""

    model_config = ConfigDict(extra="forbid")

    summary: str
    factors: list[Factor]
    missing_information: list[str]


class ExplanationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    decision_id: uuid.UUID
    model: str
    content: Explanation
    fields_not_in_input: list[str]
    attempts: int
    created_by: uuid.UUID
    created_at: datetime
    notice: str = (
        "Written afterwards by a separate AI model. It is not the original system's "
        "reasoning and has not been independently verified."
    )