import json
import uuid
from datetime import datetime, timedelta, timezone
from typing import Annotated, Any

from pydantic import (
    AfterValidator,
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
)

MAX_JSON_BYTES = 50_000


def reject_null_characters(value: str) -> str:
    if "\x00" in value:
        raise ValueError("Null characters are not allowed")
    return value


def check_json_object(value: dict[str, Any]) -> dict[str, Any]:
    try:
        text = json.dumps(value, allow_nan=False, ensure_ascii=False)
        size = len(text.encode("utf-8"))
    except (ValueError, RecursionError):
        raise ValueError("Must contain only valid JSON values")
    if size > MAX_JSON_BYTES:
        raise ValueError(f"Must be at most {MAX_JSON_BYTES} bytes")
    if "\\u0000" in json.dumps(value):
        raise ValueError("Null characters are not allowed")
    return value


def not_in_future(value: datetime) -> datetime:
    # A few minutes of slack for clocks that do not quite agree.
    if value > datetime.now(timezone.utc) + timedelta(minutes=5):
        raise ValueError("Cannot be in the future")
    return value


def short_text(max_length: int):
    return Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=1, max_length=max_length),
        AfterValidator(reject_null_characters),
    ]


JsonObject = Annotated[dict[str, Any], Field(min_length=1), AfterValidator(check_json_object)]


class ModelVersionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", protected_namespaces=())

    model_name: short_text(100)
    version: short_text(50)
    provider: short_text(100)
    description: short_text(1000) | None = None


class ModelVersionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True, protected_namespaces=())

    id: uuid.UUID
    model_name: str
    version: str
    provider: str
    description: str | None
    created_at: datetime


class DecisionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", protected_namespaces=())

    external_id: short_text(100)
    model_version_id: uuid.UUID
    decision_type: short_text(100)
    input_data: JsonObject
    output_data: JsonObject
    confidence: float | None = Field(default=None, ge=0, le=1, allow_inf_nan=False)
    reported_explanation: short_text(5000) | None = None
    decided_at: Annotated[AwareDatetime, AfterValidator(not_in_future)]


class DecisionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True, protected_namespaces=())

    id: uuid.UUID
    external_id: str
    model_version: ModelVersionRead
    decision_type: str
    input_data: dict[str, Any]
    output_data: dict[str, Any]
    confidence: float | None
    reported_explanation: str | None
    decided_at: datetime
    recorded_at: datetime
    recorded_by: uuid.UUID


class DecisionPage(BaseModel):
    total: int
    items: list[DecisionRead]