from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    MetaData,
    String,
    Table,
    UniqueConstraint,
)

metadata = MetaData()

identity_users_table = Table(
    "identity_users",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("email", String(254), nullable=False),
    Column("username", String(50), nullable=True),
    Column("person_id", String(36), nullable=True),
    Column("status", String(20), nullable=False, default="PENDING"),
    Column("version", Integer, nullable=False, default=1),
    Column(
        "created_at",
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    ),
    Column(
        "updated_at",
        DateTime(timezone=True),
        nullable=True,
        onupdate=lambda: datetime.now(timezone.utc),
    ),
    Column("created_by", String(36), nullable=True),
    Column("updated_by", String(36), nullable=True),
    Column("deleted_at", DateTime(timezone=True), nullable=True),
    Column("deleted_by", String(36), nullable=True),
    UniqueConstraint("email", name="uq_identity_users_email"),
    UniqueConstraint("username", name="uq_identity_users_username"),
    Index("ix_identity_users_status", "status"),
)

identity_credentials_table = Table(
    "identity_credentials",
    metadata,
    Column("id", String(36), primary_key=True),
    Column(
        "user_id",
        String(36),
        ForeignKey("identity_users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    ),
    Column("credential_type", String(20), nullable=False, default="password"),
    Column("password_hash", String(255), nullable=False),
    Column("password_version", Integer, nullable=False, default=1),
    Column("password_changed_at", DateTime(timezone=True), nullable=False),
    Column("password_expires_at", DateTime(timezone=True), nullable=True),
    Column("failed_attempts", Integer, nullable=False, default=0),
    Column("locked_until", DateTime(timezone=True), nullable=True),
    Column("is_active", Boolean, nullable=False, default=True),
    Column("version", Integer, nullable=False, default=1),
    Column(
        "created_at",
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    ),
    Column(
        "updated_at",
        DateTime(timezone=True),
        nullable=True,
        onupdate=lambda: datetime.now(timezone.utc),
    ),
)

identity_roles_table = Table(
    "identity_roles",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("name", String(100), nullable=False),
    Column("tenant_id", String(36), nullable=True),
    Column("description", String(255), nullable=True),
    Column("is_system", Boolean, nullable=False, default=False),
    Column("version", Integer, nullable=False, default=1),
    Column(
        "created_at",
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    ),
    Column(
        "updated_at",
        DateTime(timezone=True),
        nullable=True,
        onupdate=lambda: datetime.now(timezone.utc),
    ),
    Column("created_by", String(36), nullable=True),
    Column("updated_by", String(36), nullable=True),
    Column("deleted_at", DateTime(timezone=True), nullable=True),
    Column("deleted_by", String(36), nullable=True),
    UniqueConstraint("name", name="uq_identity_roles_name"),
    Index("ix_identity_roles_tenant_id", "tenant_id"),
)

identity_role_permissions_table = Table(
    "identity_role_permissions",
    metadata,
    Column(
        "role_id",
        String(36),
        ForeignKey("identity_roles.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column("permission_code", String(100), primary_key=True),
    Index("ix_identity_role_permissions_permission_code", "permission_code"),
)

identity_role_assignments_table = Table(
    "identity_role_assignments",
    metadata,
    Column("id", String(36), primary_key=True),
    Column(
        "user_id",
        String(36),
        ForeignKey("identity_users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    ),
    Column(
        "role_id",
        String(36),
        ForeignKey("identity_roles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    ),
    Column("tenant_id", String(36), nullable=True),
    Column("valid_from", DateTime(timezone=True), nullable=True),
    Column("valid_until", DateTime(timezone=True), nullable=True),
    Column("revoked_at", DateTime(timezone=True), nullable=True),
    Column("version", Integer, nullable=False, default=1),
    Column(
        "created_at",
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    ),
    Column(
        "updated_at",
        DateTime(timezone=True),
        nullable=True,
        onupdate=lambda: datetime.now(timezone.utc),
    ),
    Column("created_by", String(36), nullable=True),
    Column("updated_by", String(36), nullable=True),
    Column("deleted_at", DateTime(timezone=True), nullable=True),
    Column("deleted_by", String(36), nullable=True),
    Index("ix_identity_role_assignments_user_role", "user_id", "role_id"),
)

identity_sessions_table = Table(
    "identity_sessions",
    metadata,
    Column("id", String(36), primary_key=True),
    Column(
        "user_id",
        String(36),
        ForeignKey("identity_users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    ),
    Column("refresh_token_id", String(36), nullable=False),
    Column("refresh_token_hash", String(255), nullable=False),
    Column("issued_at", DateTime(timezone=True), nullable=False),
    Column("expires_at", DateTime(timezone=True), nullable=False),
    Column("last_seen_at", DateTime(timezone=True), nullable=True),
    Column("revoked_at", DateTime(timezone=True), nullable=True),
    Column("ip_address", String(45), nullable=True),
    Column("user_agent", String(255), nullable=True),
    Column("auth_method", String(20), nullable=False, default="password"),
    Column("version", Integer, nullable=False, default=1),
    Column(
        "created_at",
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    ),
    Column(
        "updated_at",
        DateTime(timezone=True),
        nullable=True,
        onupdate=lambda: datetime.now(timezone.utc),
    ),
    Column("created_by", String(36), nullable=True),
    Column("updated_by", String(36), nullable=True),
    Column("deleted_at", DateTime(timezone=True), nullable=True),
    Column("deleted_by", String(36), nullable=True),
    UniqueConstraint("refresh_token_hash", name="uq_identity_sessions_refresh_token_hash"),
    Index("ix_identity_sessions_refresh_token_id", "refresh_token_id"),
)
