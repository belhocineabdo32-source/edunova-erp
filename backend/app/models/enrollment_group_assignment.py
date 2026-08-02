import uuid
from datetime import UTC, datetime

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class EnrollmentGroupAssignment(Base):
    __tablename__ = "enrollment_group_assignments"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )
    enrollment_id: Mapped[str] = mapped_column(
        ForeignKey("enrollments.id"),
        nullable=False,
        index=True,
    )
    group_id: Mapped[str] = mapped_column(
        ForeignKey("groups.id"),
        nullable=False,
        index=True,
    )
    assigned_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(UTC),
        nullable=False,
    )
    ended_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    # BCMP-002 additive (ADR-029 §6.6): tenant mirror for scoped persistence.
    tenant_id: Mapped[str] = mapped_column(
        String(36),
        nullable=False,
        default="",
        index=True,
    )

    enrollment = relationship("Enrollment", back_populates="group_assignments")
    group = relationship("Group", back_populates="enrollment_assignments")
