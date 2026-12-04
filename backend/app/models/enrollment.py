import uuid
from datetime import UTC, datetime
from enum import Enum

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy import Enum as SqlEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class EnrollmentStatus(str, Enum):
    DRAFT = "draft"
    WAITING_PLACEMENT = "waiting_placement"
    WAITING_PAYMENT = "waiting_payment"
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    TRANSFERRED = "transferred"
    GRADUATED = "graduated"
    # ADR-029 additive members (BCMP-002) — DDD states stored in legacy
    # vocabulary; these keep legacy ORM readers functional for DDD rows.
    PENDING = "pending"
    PROMOTED = "promoted"
    WITHDRAWN = "withdrawn"
    FAILED = "failed"


class Enrollment(Base):
    __tablename__ = "enrollments"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )
    school_id: Mapped[str] = mapped_column(
        ForeignKey("schools.id"),
        nullable=False,
        index=True,
    )
    # BCMP-002 additive columns (ADR-029 §9): tenant mirror (ADR-027 1:1),
    # ConcurrencyToken version, denormalized level display copies.
    tenant_id: Mapped[str] = mapped_column(
        String(36),
        nullable=False,
        default="",
        index=True,
    )
    version: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
    )
    level_code: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="",
    )
    level_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        default="",
    )
    # RATIFIED identifier system (migration m8d3e5f7a9b1): ENR-YYYY-NNNNNN,
    # nullable for historical rows.
    enrollment_number: Mapped[str | None] = mapped_column(
        String(25),
        nullable=True,
        index=False,
    )
    student_id: Mapped[str] = mapped_column(
        ForeignKey("students.id"),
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
    current_group_id: Mapped[str | None] = mapped_column(
        ForeignKey("groups.id"),
        nullable=True,
        index=True,
    )
    status: Mapped[EnrollmentStatus] = mapped_column(
        SqlEnum(EnrollmentStatus),
        default=EnrollmentStatus.DRAFT,
        nullable=False,
    )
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

    student = relationship("Student", back_populates="enrollments")
    subject = relationship("Subject", back_populates="enrollments")
    program = relationship("Program", back_populates="enrollments")
    level = relationship("Level", back_populates="enrollments")
    current_group = relationship("Group", back_populates="current_enrollments")
    group_assignments = relationship(
        "EnrollmentGroupAssignment",
        back_populates="enrollment",
        cascade="all, delete-orphan",
        order_by="EnrollmentGroupAssignment.assigned_at",
    )
    attendance_records = relationship(
        "Attendance", back_populates="enrollment", cascade="all, delete-orphan"
    )
    financial_contract = relationship(
        "FinancialContract",
        back_populates="enrollment",
        uselist=False,
        cascade="all, delete-orphan",
    )
