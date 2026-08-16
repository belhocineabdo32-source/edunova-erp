import uuid
from datetime import UTC, datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class Scope(Base):
    """ADR-044 Phase 1 (Q3) — Scope/Unit: Level → 0..N Scope, each Scope
    belongs to exactly ONE Level. Tenant-scoped, code unique per level
    (``uq_scope_code_per_level``). Academic curriculum scope — distinct from
    the lesson-level ``unit_number`` label. School-specific naming (Unit /
    Chapter / Scope) is expressed via the configured code/name."""

    __tablename__ = "scopes"

    __table_args__ = (
        UniqueConstraint(
            "level_id",
            "code",
            name="uq_scope_code_per_level",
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

    level_id: Mapped[str] = mapped_column(
        ForeignKey("levels.id"),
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

    level = relationship(
        "Level",
        back_populates="scopes",
    )
