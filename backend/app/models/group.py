import uuid
from datetime import UTC, datetime
from enum import Enum

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy import (
    Enum as SqlEnum,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class GroupStatus(str, Enum):
    PLANNING = "planning"
    OPEN = "open"
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    ARCHIVED = "archived"


class Group(Base):
    __tablename__ = "groups"

    __table_args__ = (
        UniqueConstraint(
            "school_id",
            "code",
            name="uq_group_code_per_school",
        ),
    )

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )

    # BCMP-003 additive columns (ADR-030 §7): tenant_id mirrors school_id
    # (ADR-027 zero translation), version = ConcurrencyToken.
    tenant_id: Mapped[str] = mapped_column(
        String(36),
        nullable=False,
        default="",
        index=True,
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    school_id: Mapped[str] = mapped_column(
        ForeignKey("schools.id"),
        nullable=False,
        index=True,
    )

    subject_id: Mapped[str] = mapped_column(
        ForeignKey("subjects.id"),
        nullable=False,
        index=True,
    )

    # D2 optional academic depth (migration d2a1b2c3d4e5): Program/Level are
    # NULL when the real academic structure does not use them.
    program_id: Mapped[str | None] = mapped_column(
        ForeignKey("programs.id"),
        nullable=True,
        index=True,
    )

    level_id: Mapped[str | None] = mapped_column(
        ForeignKey("levels.id"),
        nullable=True,
        index=True,
    )

    # S4 (F-DP-03) — logical book package assignment (``entity_id``).
    book_package_id: Mapped[str | None] = mapped_column(
        String(36), nullable=True, index=True
    )

    code: Mapped[str] = mapped_column(String(20), nullable=False)
    # RATIFIED identifier system (migration m8d3e5f7a9b1): canonical
    # Educational Segment (K/T/S/GA) + historical/source-system code.
    segment: Mapped[str | None] = mapped_column(String(2), nullable=True)
    legacy_source_code: Mapped[str | None] = mapped_column(String(50), nullable=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    branch: Mapped[str | None] = mapped_column(String(100), nullable=True)
    min_capacity: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    max_capacity: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    status: Mapped[GroupStatus] = mapped_column(
        SqlEnum(GroupStatus),
        default=GroupStatus.PLANNING,
        nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(UTC),
        nullable=False,
    )
    created_by: Mapped[str | None] = mapped_column(String(36), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
        nullable=False,
    )
    updated_by: Mapped[str | None] = mapped_column(String(36), nullable=True)

    school = relationship("School", back_populates="groups")
    subject = relationship("Subject", back_populates="groups")
    program = relationship("Program", back_populates="groups")
    level = relationship("Level", back_populates="groups")
    current_enrollments = relationship(
        "Enrollment",
        back_populates="current_group",
        foreign_keys="Enrollment.current_group_id",
    )
    enrollment_assignments = relationship(
        "EnrollmentGroupAssignment",
        back_populates="group",
        cascade="all, delete-orphan",
    )
    sessions = relationship(
        "LearningSession", back_populates="group", cascade="all, delete-orphan"
    )
