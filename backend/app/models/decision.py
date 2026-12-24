import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.model_version import ModelVersion


class Decision(Base):
    __tablename__ = "decisions"
    __table_args__ = (
        UniqueConstraint("organization_id", "external_id", name="uq_decisions_external_id"),
        # A decision can only use a model version from its own organization.
        ForeignKeyConstraint(
            ["organization_id", "model_version_id"],
            ["model_versions.organization_id", "model_versions.id"],
            ondelete="RESTRICT",
        ),
        CheckConstraint("confidence >= 0 AND confidence <= 1", name="confidence_range"),
        Index("ix_decisions_org_recorded", "organization_id", "recorded_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="RESTRICT")
    )
    model_version_id: Mapped[uuid.UUID]
    external_id: Mapped[str] = mapped_column(String(100))
    decision_type: Mapped[str] = mapped_column(String(100))
    input_data: Mapped[dict[str, Any]] = mapped_column(JSONB)
    output_data: Mapped[dict[str, Any]] = mapped_column(JSONB)
    confidence: Mapped[float | None]
    reported_explanation: Mapped[str | None] = mapped_column(Text)
    decided_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    recorded_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))

    model_version: Mapped[ModelVersion] = relationship(lazy="joined")