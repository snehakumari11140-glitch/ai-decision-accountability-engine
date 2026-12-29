import uuid
from datetime import datetime
from typing import Annotated, Any, Literal

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    StringConstraints,
    model_validator,
)

from app.schemas.decision import DecisionRead, JsonObject, reject_null_characters
from app.schemas.evaluation import Outcome

Action = Literal["approve", "reject", "override"]
Reason = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=10, max_length=2000),
    AfterValidator(reject_null_characters),
]


class ReviewCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: Action
    reason: Reason
    override_output: JsonObject | None = None

    @model_validator(mode="after")
    def check_override(self) -> "ReviewCreate":
        if self.action == "override" and self.override_output is None:
            raise ValueError("override_output is required when overriding")
        if self.action != "override" and self.override_output is not None:
            raise ValueError("override_output is only allowed when overriding")
        return self


class ReviewRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    decision_id: uuid.UUID
    evaluation_id: uuid.UUID
    action: Action
    reason: str
    override_output: dict[str, Any] | None
    reviewer_id: uuid.UUID
    created_at: datetime


class PendingReview(BaseModel):
    outcome: Outcome
    decision: DecisionRead