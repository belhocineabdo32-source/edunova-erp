from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import (
    Mapped,
    mapped_column,
    relationship,
)

from app.db.session import Base


class Subject(Base):
    """
    Educational Subject.

    Examples:
        - English
        - French
        - German
        - Mathematics
    """

    __tablename__ = "subjects"

    __table_args__ = (
        UniqueConstraint(
            "school_id",
            "code",
            name="uq_subject_code_per_school",
        ),
        UniqueConstraint(
            "school_id",
            "name",
            name="uq_subject_name_per_school",
        ),
    )

    # ---------------------------------
    # Primary Key
    # ---------------------------------

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )

    # ---------------------------------
    # Foreign Keys
    # ---------------------------------

    school_id: Mapped[str] = mapped_column(
        ForeignKey("schools.id"),
        nullable=False,
        index=True,
    )

    # ---------------------------------
    # Basic Information
    # ---------------------------------

    code: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    # ---------------------------------
    # Canonical Token
    # ---------------------------------

    # RATIFIED canonical Group-code Subject Token (2026-08-19) — e.g.
    # English -> EN. System-level, NOT tenant-configurable, distinct from
    # ``code`` (Subject.code != Subject.token). NULL = unresolved: Group
    # operational-code generation is rejected for such Subjects.
    token: Mapped[str | None] = mapped_column(
        String(4),
        nullable=True,
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    # ---------------------------------
    # Display
    # ---------------------------------

    display_order: Mapped[int] = mapped_column(
        Integer,
        default=1,
        nullable=False,
    )

    color: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True,
    )

    icon: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    # ---------------------------------
    # Status
    # ---------------------------------

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )

    # ADR-036 §8 — additive modernization columns: tenant_id mirrors
    # school_id (ADR-027 zero translation); version = ConcurrencyToken
    # (ADR-028 P4). BCMP-002…008 catalog precedent.
    tenant_id: Mapped[str] = mapped_column(
        String(36),
        nullable=False,
        default="",
    )
    version: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
    )

    # ---------------------------------
    # Audit
    # ---------------------------------

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(UTC),
    )

    created_by: Mapped[str | None] = mapped_column(
        String(36),
        nullable=True,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
    )

    updated_by: Mapped[str | None] = mapped_column(
        String(36),
        nullable=True,
    )

    # ---------------------------------
    # Relationships
    # ---------------------------------

    school = relationship(
        "School",
        back_populates="subjects",
    )

    # ADR-036 R-2: NO cascade directives — the ORM must never cascade-
    # delete certified Enrollment/Group rows (legacy
    # ``cascade="all, delete-orphan"`` removed; delete is rejected by
    # ADR-036 R-1 and the PG FKs (NO ACTION) are the only delete barrier).
    groups = relationship(
        "Group",
        back_populates="subject",
    )
    enrollments = relationship(
        "Enrollment",
        back_populates="subject",
    )

    # ---------------------------------
    # Business Methods
    # ---------------------------------

    def activate(self) -> None:
        self.is_active = True

    def deactivate(self) -> None:
        self.is_active = False
