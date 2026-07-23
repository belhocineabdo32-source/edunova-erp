from sqlalchemy.orm import Session

from app.models.class_model import Class
from app.repositories.base_repository import BaseRepository


class ClassRepository(BaseRepository[Class]):
    model = Class

    def __init__(self, db: Session):
        super().__init__(db)
