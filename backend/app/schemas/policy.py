import uuid
from datetime import datetime
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictBool,
    StrictFloat,
    StrictInt,
    model_validator,
)

from app.schemas.decision import short_text

Source = Literal["input", "output", "confidence"]
Operator = Literal["eq", "ne", "gt", "gte", "lt", "lte"]
Effect = Literal["require_approval", "violation"]
FiniteFloat = Annotated[StrictFloat, Field(allow_inf_nan=False)]
RuleValue = StrictBool | StrictInt | FiniteFloat | short_text(200)


class PolicyCreate(BaseModel):
    """Triggers when: <source>.<field_name> <operator> <value>."""

    model_config = ConfigDict(extra="forbid")

    name: short_text(100)
    decision_type: short_text(100)
    source: Source
    field_name: short_text(100) | None = None
    operator: Operator
    value: RuleValue
    effect: Effect

    @model_validator(mode="after")
    def check_rule(self) -> "PolicyCreate":
        if self.source == "confidence" and self.field_name is not None:
            raise ValueError("field_name must be empty when source is confidence")
        if self.source != "confidence" and self.field_name is None:
            raise ValueError("field_name is required for input and output rules")

        is_number = isinstance(self.value, (int, float)) and not isinstance(self.value, bool)
        needs_number = self.source == "confidence" or self.operator not in ("eq", "ne")
        if needs_number and not is_number:
            raise ValueError("This rule needs a numeric value")
        return self


class PolicyUpdate(BaseModel):
    """Rules are never edited; they can only be switched on or off."""

    model_config = ConfigDict(extra="forbid")

    is_active: StrictBool


class PolicyRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    decision_type: str
    source: Source
    field_name: str | None
    operator: Operator
    value: bool | int | float | str
    effect: Effect
    is_active: bool
    created_at: datetime