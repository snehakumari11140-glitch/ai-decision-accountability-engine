import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Review(Base):
    __tablename__ = "reviews"
    __table_args__ = (
        CheckConstraint("action IN ('approve', 'reject', 'override')", name="action_valid"),
        CheckConstraint(
            "(action = 'override') = (override_output IS NOT NULL)",
            name="override_has_output",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    # unique: each decision gets one final review, even if two people click at once.
    decision_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("decisions.id", ondelete="RESTRICT"), unique=True
    )
    evaluation_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("policy_evaluations.id", ondelete="RESTRICT")
    )
    action: Mapped[str] = mapped_column(String(10))
    reason: Mapped[str] = mapped_column(Text)
    override_output: Mapped[dict[str, Any] | None] = mapped_column(JSONB(none_as_null=True))
    reviewer_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )