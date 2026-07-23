from __future__ import annotations

from builtins import list as List
from typing import Any, Generic, TypeVar, cast

from sqlalchemy.orm import Query, Session

T = TypeVar("T")


class BaseRepository(Generic[T]):
    """
    Base repository for all repositories.

    Repositories are responsible only for data persistence.
    They never commit transactions.
    """

    model: type[T]

    def __init__(
        self,
        db: Session,
    ) -> None:
        self.db = db

    # ---------------------------------
    # Query
    # ---------------------------------

    @property
    def query(self) -> Query:
        return self.db.query(self.model)

    # ---------------------------------
    # Get
    # ---------------------------------

    def get(
        self,
        object_id: str,
    ) -> T | None:

        return self.query.filter(cast(Any, self.model).id == object_id).first()

    # ---------------------------------
    # List
    # ---------------------------------

    def list(self) -> List[T]:
        return self.query.all()

    # ---------------------------------
    # Find One
    # ---------------------------------

    def find_one_by(
        self,
        **filters: Any,
    ) -> T | None:

        return self.query.filter_by(**filters).first()

    # ---------------------------------
    # Find Many
    # ---------------------------------

    def find_by(
        self,
        **filters: Any,
    ) -> List[T]:

        return self.query.filter_by(**filters).all()

    # ---------------------------------
    # Exists
    # ---------------------------------

    def exists(
        self,
        **filters: Any,
    ) -> bool:

        return self.find_one_by(**filters) is not None

    # ---------------------------------
    # Count
    # ---------------------------------

    def count(
        self,
        **filters: Any,
    ) -> int:

        return self.query.filter_by(**filters).count()

    # ---------------------------------
    # Add
    # ---------------------------------

    def add(
        self,
        obj: T,
    ) -> T:

        self.db.add(obj)
        self.db.flush()
        self.db.refresh(obj)

        return obj

    # ---------------------------------
    # Update
    # ---------------------------------

    def update(
        self,
        obj: T,
    ) -> T:

        self.db.flush()
        self.db.refresh(obj)

        return obj

    # ---------------------------------
    # Delete
    # ---------------------------------

    def delete(
        self,
        obj: T,
    ) -> None:

        self.db.delete(obj)
        self.db.flush()

    # ---------------------------------
    # Refresh
    # ---------------------------------

    def refresh(
        self,
        obj: T,
    ) -> None:

        self.db.refresh(obj)

    # ---------------------------------
    # Flush
    # ---------------------------------

    def flush(self) -> None:
        self.db.flush()
