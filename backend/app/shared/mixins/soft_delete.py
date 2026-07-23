from datetime import datetime

from sqlalchemy import DateTime
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column


class SoftDeleteMixin:
    archived_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )
