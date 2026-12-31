import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class DecisionExplanation(Base):
    __tablename__ = "decision_explanations"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    decision_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("decisions.id", ondelete="RESTRICT"), index=True
    )
    model: Mapped[str] = mapped_column(String(100))  # which AI wrote it
    content: Mapped[dict[str, Any]] = mapped_column(JSONB)
    fields_not_in_input: Mapped[list[str]] = mapped_column(JSONB)
    attempts: Mapped[int]
    created_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )