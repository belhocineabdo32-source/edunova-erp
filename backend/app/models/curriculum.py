import uuid
from datetime import UTC, datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class Curriculum(Base):
    """ADR-044 Phase 1 (Q1/Q2) — Curriculum is the authoritative parent of
    Level: Program → 0..N Curriculum → 0..N Level. Tenant-scoped, code unique
    per program (``uq_curriculum_code_per_program``). Mirrors the Program/Level
    column conventions (id String(36) uuid, school_id FK, tenant_id mirror,
    version ConcurrencyToken, boolean ``is_active`` only — no status enum)."""

    __tablename__ = "curricula"

    __table_args__ = (
        UniqueConstraint(
            "program_id",
            "code",
            name="uq_curriculum_code_per_program",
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

    program = relationship(
        "Program",
        back_populates="curricula",
    )

    levels = relationship(
        "Level",
        back_populates="curriculum",
        cascade="all, delete-orphan",
    )
