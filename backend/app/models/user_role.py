from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base

if TYPE_CHECKING:
    from app.models.role import Role
    from app.models.user import User


class UserRole(Base):
    __tablename__ = "user_roles"

    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id"),
        primary_key=True,
    )

    role_id: Mapped[str] = mapped_column(
        ForeignKey("roles.id"),
        primary_key=True,
    )

    user: Mapped["User"] = relationship(
        back_populates="roles",
    )

    role: Mapped["Role"] = relationship(
        back_populates="users",
    )
