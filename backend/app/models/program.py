import uuid
from datetime import UTC, datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
    false,
)
from sqlalchemy.orm import (
    Mapped,
    mapped_column,
    relationship,
)

from app.db.session import Base


class Program(Base):
    __tablename__ = "programs"

    __table_args__ = (
        UniqueConstraint(
            "school_id",
            "code",
            name="uq_program_code_per_school",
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

    # ACT-23 (ADR-033 §20.6, Amendment A2): the program declares whether a
    # placement test is required. ``BOOLEAN NOT NULL DEFAULT false`` — the
    # server default is what lets migration e5f6a7b8c3d4 add a NOT NULL column
    # to a populated table without changing any existing program's behaviour.
    # Not on Curriculum, Level or Scope (§20.6), and there is no
    # ``PlacementPolicy`` companion (§20.8 keeps it forbidden).
    requires_placement_test: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default=false(),
        nullable=False,
    )

    # R-2.2 (migration t3c4d5e6f7a8): the Subject this Program belongs to —
    # the authoritative Subject → Program relationship Product Truth V3 §8.1
    # records as DECIDED. Reference identity to ``subjects.id`` on the ADR-036
    # R-4 anchor contract: nullable, no cascade (deleting a referenced Subject
    # is refused by Subject's own reference guard, not silently propagated
    # here), and no ORM ``relationship()`` — Program does not embed Subject.
    subject_id: Mapped[str | None] = mapped_column(
        ForeignKey("subjects.id"),
        nullable=True,
        index=True,
    )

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

    school = relationship(
        "School",
        back_populates="programs",
    )
    classes = relationship(
        "Class",
        back_populates="program",
        cascade="all, delete-orphan",
    )
    # ADR-044 Phase 1 (Q1): Program → 0..N Curriculum (new children).
    # The legacy Program→Level relationship is superseded: Level is reached
    # through Level → Curriculum → Program (Q2).
    curricula = relationship(
        "Curriculum",
        back_populates="program",
        cascade="all, delete-orphan",
    )
    groups = relationship(
        "Group",
        back_populates="program",
        cascade="all, delete-orphan",
    )
    enrollments = relationship(
        "Enrollment",
        back_populates="program",
        cascade="all, delete-orphan",
    )
