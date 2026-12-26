import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    String,
    UniqueConstraint,
    func,
    true,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Policy(Base):
    __tablename__ = "policies"
    __table_args__ = (
        UniqueConstraint("organization_id", "name", name="uq_policies_org_name"),
        CheckConstraint("source IN ('input', 'output', 'confidence')", name="source_valid"),
        CheckConstraint("operator IN ('eq', 'ne', 'gt', 'gte', 'lt', 'lte')", name="operator_valid"),
        CheckConstraint("effect IN ('require_approval', 'violation')", name="effect_valid"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="RESTRICT")
    )
    name: Mapped[str] = mapped_column(String(100))
    decision_type: Mapped[str] = mapped_column(String(100))
    source: Mapped[str] = mapped_column(String(20))
    field_name: Mapped[str | None] = mapped_column(String(100))
    operator: Mapped[str] = mapped_column(String(3))
    value: Mapped[Any] = mapped_column(JSONB)
    effect: Mapped[str] = mapped_column(String(20))
    is_active: Mapped[bool] = mapped_column(server_default=true())
    created_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )