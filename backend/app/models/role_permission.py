from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base

if TYPE_CHECKING:
    from app.models.permission import Permission
    from app.models.role import Role


class RolePermission(Base):
    __tablename__ = "role_permissions"

    role_id: Mapped[str] = mapped_column(
        ForeignKey("roles.id"),
        primary_key=True,
    )

    permission_id: Mapped[str] = mapped_column(
        ForeignKey("permissions.id"),
        primary_key=True,
    )

    role: Mapped["Role"] = relationship(
        back_populates="permissions",
    )

    permission: Mapped["Permission"] = relationship(
        back_populates="roles",
    )
