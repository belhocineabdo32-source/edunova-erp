from datetime import date, datetime
from decimal import Decimal
import uuid

from sqlalchemy import (
    String,
    Date,
    DateTime,
    Numeric,
    ForeignKey,
)

from sqlalchemy.orm import (
    Mapped,
    mapped_column,
    relationship,
)

from app.db.session import Base


class Teacher(Base):
    __tablename__ = "teachers"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )

    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id"),
        unique=True,
        nullable=False,
        index=True,
    )

    employee_code: Mapped[str] = mapped_column(
        String(30),
        unique=True,
        nullable=False,
        index=True,
    )

    specialization: Mapped[str | None] = mapped_column(
        String(100),
    )

    qualification: Mapped[str | None] = mapped_column(
        String(150),
    )

    hire_date: Mapped[date | None] = mapped_column(
        Date,
    )

    salary: Mapped[Decimal | None] = mapped_column(
        Numeric(10, 2),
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

    user = relationship(
        "User",
        back_populates="teacher",
    )
