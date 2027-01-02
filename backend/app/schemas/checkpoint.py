from datetime import datetime

from pydantic import BaseModel


class CheckpointCreated(BaseModel):
    sequence: int
    entry_hash: str
    transaction_hash: str


class CheckpointStatus(BaseModel):
    sequence: int
    entry_hash: str
    stored_at: datetime
    matches: bool


class CheckpointReport(BaseModel):
    valid: bool | None  # None means there is nothing to compare with
    problem: str | None
    checkpoints: list[CheckpointStatus]