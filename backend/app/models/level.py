import uuid
from datetime import UTC, datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class Level(Base):
    __tablename__ = "levels"

    __table_args__ = (
        UniqueConstraint(
            "program_id",
            "code",
            name="uq_level_code_per_program",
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

    # BCMP-004 additive columns (ADR-031 §7): tenant_id mirrors school_id
    # (ADR-027 zero translation), version = ConcurrencyToken.
    tenant_id: Mapped[str] = mapped_column(
        String(36),
        nullable=False,
        default="",
        index=True,
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    program_id: Mapped[str] = mapped_column(
        ForeignKey("programs.id"),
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
        nullable=True,
    )

    display_order: Mapped[int] = mapped_column(
        Integer,
        default=1,
        nullable=False,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(UTC),
        nullable=False,
    )

    created_by: Mapped[str | None] = mapped_column(
        String(36),
        nullable=True,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
        nullable=False,
    )

    updated_by: Mapped[str | None] = mapped_column(
        String(36),
        nullable=True,
    )

    school = relationship(
        "School",
        back_populates="levels",
    )

    program = relationship(
        "Program",
        back_populates="levels",
    )

    groups = relationship(
        "Group",
        back_populates="level",
        cascade="all, delete-orphan",
    )
    enrollments = relationship(
        "Enrollment",
        back_populates="level",
        cascade="all, delete-orphan",
    )
