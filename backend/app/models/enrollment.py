import uuid
from datetime import UTC, datetime
from enum import Enum

from sqlalchemy import DateTime, ForeignKey, String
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
    program_id: Mapped[str] = mapped_column(
        ForeignKey("programs.id"),
        nullable=False,
        index=True,
    )
    level_id: Mapped[str] = mapped_column(
        ForeignKey("levels.id"),
        nullable=False,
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
