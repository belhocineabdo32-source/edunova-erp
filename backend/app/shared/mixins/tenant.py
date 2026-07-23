from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column


class TenantMixin:
    school_id: Mapped[str] = mapped_column(
        ForeignKey("schools.id"),
        index=True,
        nullable=False,
    )
