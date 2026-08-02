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

    def get(
        self,
        object_id: str,
    ) -> T | None:
        return self.db.query(self.model).filter(
            cast(Any, self.model).id == object_id
        ).first()

    def find_one_by(
        self,
        **filters,
    ) -> T | None:
        return self.db.query(self.model).filter_by(**filters).first()

    def find_by(
        self,
        **filters,
    ) -> List[T]:
        return self.db.query(self.model).filter_by(**filters).all()

    def exists(
        self,
        **filters,
    ) -> bool:
        return self.find_one_by(**filters) is not None

    def count(
        self,
        **filters,
    ) -> int:
        return self.db.query(self.model).filter_by(**filters).count()

    def add(
        self,
        obj: T,
    ) -> None:
        self.db.add(obj)

    def remove(
        self,
        obj: T,
    ) -> None:
        self.db.delete(obj)

    def refresh(
        self,
        obj: T,
    ):
        self.db.refresh(obj)
