import uuid
from datetime import date, datetime
from enum import Enum

from sqlalchemy import (
    Date,
    DateTime,
    ForeignKey,
    String,
)
from sqlalchemy import (
    Enum as SqlEnum,
)
from sqlalchemy.orm import (
    Mapped,
    mapped_column,
    relationship,
)

from app.db.session import Base


class StudentStatus(str, Enum):
    ACTIVE = "active"
    SUSPENDED = "suspended"
    GRADUATED = "graduated"
    TRANSFERRED = "transferred"


class Gender(str, Enum):
    MALE = "male"
    FEMALE = "female"


class Student(Base):
    __tablename__ = "students"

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

    student_code: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        index=True,
    )

    # RATIFIED identifier system (migration m8d3e5f7a9b1) — historical/
    # source-system code preserved separately from the canonical
    # generated STU-YYYY-NNNNNN (student_code).
    legacy_source_code: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    first_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    last_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    gender: Mapped[Gender] = mapped_column(
        SqlEnum(Gender),
        nullable=False,
    )

    birth_date: Mapped[date | None] = mapped_column(
        Date,
    )

    email: Mapped[str | None] = mapped_column(
        String(255),
    )

    phone: Mapped[str | None] = mapped_column(
        String(30),
    )

    address: Mapped[str | None] = mapped_column(
        String(255),
    )

    guardian_name: Mapped[str | None] = mapped_column(
        String(150),
    )

    guardian_phone: Mapped[str | None] = mapped_column(
        String(30),
    )

    enrollment_date: Mapped[date] = mapped_column(
        Date,
        default=date.today,
    )

    status: Mapped[StudentStatus] = mapped_column(
        SqlEnum(StudentStatus),
        default=StudentStatus.ACTIVE,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )

    school = relationship(
        "School",
        back_populates="students",
    )
    enrollments = relationship(
        "Enrollment",
        back_populates="student",
        cascade="all, delete-orphan",
    )
