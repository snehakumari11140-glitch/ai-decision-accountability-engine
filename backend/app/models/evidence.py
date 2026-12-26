import hashlib
import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


def fingerprint(content: str) -> str:
    """Return the SHA-256 hash of the content as 64 hexadecimal characters."""
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


class Evidence(Base):
    __tablename__ = "evidence"
    __table_args__ = (
        CheckConstraint("evidence_type IN ('document', 'data', 'note')", name="type_valid"),
        CheckConstraint("length(content_sha256) = 64", name="sha256_length"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    decision_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("decisions.id", ondelete="RESTRICT"), index=True
    )
    title: Mapped[str] = mapped_column(String(200))
    evidence_type: Mapped[str] = mapped_column(String(20))
    content: Mapped[str] = mapped_column(Text)
    content_sha256: Mapped[str] = mapped_column(String(64))
    added_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    @property
    def fingerprint_matches(self) -> bool:
        """True if the stored content still produces the stored hash."""
        return fingerprint(self.content) == self.content_sha256