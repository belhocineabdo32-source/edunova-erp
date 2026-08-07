import uuid
from datetime import date, datetime
from enum import Enum

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    String,
    UniqueConstraint,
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


class AcademicYearStatus(str, Enum):
    PLANNED = "planned"
    ACTIVE = "active"
    CLOSED = "closed"
    ARCHIVED = "archived"


class AcademicYear(Base):
    __tablename__ = "academic_years"
    __table_args__ = (
        UniqueConstraint(
            "school_id",
            "name",
            name="uq_school_academic_year",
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

    name: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    start_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
    )

    end_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
    )

    status: Mapped[AcademicYearStatus] = mapped_column(
        SqlEnum(AcademicYearStatus),
        default=AcademicYearStatus.PLANNED,
        nullable=False,
    )

    is_current: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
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
        back_populates="academic_years",
    )
    # ADR-038 R-2: NO cascade directives — the ORM must never cascade-
    # delete Classes (the legacy ``cascade="all, delete-orphan"`` is
    # removed; the DB FK is NO ACTION in Postgres). Delete remains
    # rejected at every boundary (no DELETE route; the close-guard 409
    # while any tenant-scoped Class row references the year — R-3) so
    # this relationship is read-navigation only.
    classes = relationship(
        "Class",
        back_populates="academic_year",
    )
