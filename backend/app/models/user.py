import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    String,
)
from sqlalchemy.orm import (
    Mapped,
    mapped_column,
    relationship,
)

from app.db.session import Base


# Legacy credential marker (ID-008 / TECH-004): the Identity platform owns
# credentials (identity_credentials). The legacy `users` row is retained only
# as the business FK anchor for the Teacher profile and dev provisioning
# (create_admin), so its NOT NULL `password_hash` column carries this
# non-verifiable sentinel instead of a usable hash. Nothing authenticates
# against the legacy table anymore (legacy auth stack retired by TECH-002).
LEGACY_AUTH_DISABLED_HASH = "!legacy-auth-disabled"


class User(Base):
    __tablename__ = "users"

    # -------------------------
    # Primary Key
    # -------------------------

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )

    # -------------------------
    # School
    # -------------------------

    school_id: Mapped[str] = mapped_column(
        ForeignKey("schools.id"),
        nullable=False,
        index=True,
    )

    # -------------------------
    # Personal Information
    # -------------------------

    first_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    last_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        index=True,
        nullable=False,
    )

    phone: Mapped[str | None] = mapped_column(
        String(30),
    )

    # -------------------------
    # Authentication
    # -------------------------

    password_hash: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )

    is_superuser: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
    )

    # -------------------------
    # Audit
    # -------------------------

    last_login: Mapped[datetime | None] = mapped_column(
        DateTime,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False,
    )

    # -------------------------
    # Relationships
    # -------------------------

    school = relationship(
        "School",
        back_populates="users",
    )


    teacher = relationship(
        "Teacher",
        back_populates="user",
        uselist=False,
    )
