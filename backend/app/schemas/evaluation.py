import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict

Outcome = Literal["no_policies", "passed", "approval_required", "violation", "indeterminate"]


class EvaluationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    decision_id: uuid.UUID
    outcome: Outcome
    results: list[dict[str, Any]]
    evaluated_by: uuid.UUID
    created_at: datetime