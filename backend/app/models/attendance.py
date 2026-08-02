import uuid
from datetime import UTC, datetime
from enum import Enum

from sqlalchemy import DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy import Enum as SqlEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class AttendanceStatus(str, Enum):
    PRESENT = "present"
    LATE = "late"
    ABSENT = "absent"
    EXCUSED = "excused"


class Attendance(Base):
    __tablename__ = "attendance_records"
    __table_args__ = (
        UniqueConstraint(
            "enrollment_id", "session_id", name="uq_attendance_per_enrollment_session"
        ),
    )

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    school_id: Mapped[str] = mapped_column(
        ForeignKey("schools.id"), nullable=False, index=True
    )
    enrollment_id: Mapped[str] = mapped_column(
        ForeignKey("enrollments.id"), nullable=False, index=True
    )
    session_id: Mapped[str] = mapped_column(
        ForeignKey("learning_sessions.id"), nullable=False, index=True
    )
    status: Mapped[AttendanceStatus] = mapped_column(
        SqlEnum(AttendanceStatus), nullable=False
    )
    notes: Mapped[str | None] = mapped_column(String(500), nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(UTC), nullable=False
    )

    enrollment = relationship("Enrollment", back_populates="attendance_records")
    session = relationship("LearningSession", back_populates="attendance_records")
