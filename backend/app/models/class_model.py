from datetime import datetime
import uuid

from sqlalchemy import (
    String,
    Integer,
    Boolean,
    DateTime,
    ForeignKey,
    UniqueConstraint,
)

from sqlalchemy.orm import (
    Mapped,
    mapped_column,
    relationship,
)

from app.db.session import Base


class Class(Base):
    __tablename__ = "classes"

    __table_args__ = (
        UniqueConstraint(
            "school_id",
            "code",
            name="uq_class_code_per_school",
        ),
    )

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

    program_id: Mapped[str] = mapped_column(
        ForeignKey("programs.id"),
        nullable=False,
        index=True,
    )

    academic_year_id: Mapped[str] = mapped_column(
        ForeignKey("academic_years.id"),
        nullable=False,
        index=True,
    )

    code: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    description: Mapped[str | None] = mapped_column(
        String(255),
    )

    capacity: Mapped[int] = mapped_column(
        Integer,
        default=30,
    )

    display_order: Mapped[int] = mapped_column(
        Integer,
        default=1,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
    )

    created_by: Mapped[str | None] = mapped_column(
        String(36),
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )

    updated_by: Mapped[str | None] = mapped_column(
        String(36),
    )

    school = relationship(
        "School",
        back_populates="classes",
    )

    program = relationship(
        "Program",
        back_populates="classes",
    )

    academic_year = relationship(
        "AcademicYear",
        back_populates="classes",
    )
