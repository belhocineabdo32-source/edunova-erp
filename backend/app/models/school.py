from sqlalchemy import String, Boolean, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime
import uuid
from app.db.session import Base
from sqlalchemy.orm import relationship


class School(Base):
    __tablename__ = "schools"

    # Primary Key
    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )

    # School Information
    name: Mapped[str] = mapped_column(String(255), nullable=False)

    code: Mapped[str] = mapped_column(
        String(50), unique=True, index=True, nullable=False
    )

    email: Mapped[str | None] = mapped_column(String(255))

    phone: Mapped[str | None] = mapped_column(String(30))

    address: Mapped[str | None] = mapped_column(String(500))

    logo: Mapped[str | None] = mapped_column(String(500))

    language: Mapped[str] = mapped_column(String(10), default="fr")

    timezone: Mapped[str] = mapped_column(String(50), default="Africa/Algiers")

    currency: Mapped[str] = mapped_column(String(10), default="DZD")

    # SaaS

    subscription_plan: Mapped[str] = mapped_column(String(50), default="free")

    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    # Audit

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )
    users = relationship("User", back_populates="school", cascade="all, delete-orphan")
    students = relationship(
        "Student",
        back_populates="school",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    academic_years = relationship(
        "AcademicYear",
        back_populates="school",
        cascade="all, delete-orphan",
    )
    programs = relationship(
        "Program",
        back_populates="school",
        cascade="all, delete-orphan",
    )
    classes = relationship(
        "Class",
        back_populates="school",
        cascade="all, delete-orphan",
    )
    levels = relationship(
        "Level",
        back_populates="school",
        cascade="all, delete-orphan",
    )
    subjects = relationship(
        "Subject",
        back_populates="school",
        cascade="all, delete-orphan",
    )
    groups = relationship(
        "Group",
        back_populates="school",
        cascade="all, delete-orphan",
    )
