from __future__ import annotations

from builtins import list as List
from typing import Any, Generic, TypeVar, cast

from sqlalchemy.orm import Session

T = TypeVar("T")


class BaseRepository(Generic[T]):
    def __init__(
        self,
        db: Session,
        model: type[T],
    ):
        self.db = db
        self.model = model

    # -------------------------
    # Get by ID
    # -------------------------

    def get(
        self,
        object_id: str,
    ) -> T | None:

        return (
            self.db.query(self.model)
            .filter(cast(Any, self.model).id == object_id)
            .first()
        )

    # -------------------------
    # Find One
    # -------------------------

    def find_one_by(
        self,
        **filters,
    ) -> T | None:

        return self.db.query(self.model).filter_by(**filters).first()

    # -------------------------
    # Find Many
    # -------------------------

    def find_by(
        self,
        **filters,
    ) -> List[T]:

        return self.db.query(self.model).filter_by(**filters).all()

    # -------------------------
    # Exists
    # -------------------------

    def exists(
        self,
        **filters,
    ) -> bool:

        return self.find_one_by(**filters) is not None

    # -------------------------
    # Count
    # -------------------------

    def count(
        self,
        **filters,
    ) -> int:

        return self.db.query(self.model).filter_by(**filters).count()

    # -------------------------
    # Create
    # -------------------------

    def add(
        self,
        obj: T,
    ) -> T:

        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)

        return obj

    # -------------------------
    # Update
    # -------------------------

    def update(
        self,
        obj: T,
        values: dict,
    ) -> T:

        for key, value in values.items():
            setattr(
                obj,
                key,
                value,
            )

        self.db.commit()
        self.db.refresh(obj)

        return obj

    # -------------------------
    # Delete
    # -------------------------

    def delete(
        self,
        obj: T,
    ) -> None:

        self.db.delete(obj)
        self.db.commit()

    # -------------------------
    # Refresh
    # -------------------------

    def refresh(
        self,
        obj: T,
    ):

        self.db.refresh(obj)
