from sqlalchemy.orm import Session

from app.models.school import School
from app.repositories.base_repository import BaseRepository


class SchoolRepository(BaseRepository[School]):
    model = School

    def __init__(self, db: Session):
        super().__init__(db)

    def get_by_code(
        self,
        code: str,
    ) -> School | None:

        return self.db.query(School).filter(School.code == code).first()
