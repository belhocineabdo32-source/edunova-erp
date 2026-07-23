from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.schemas.level import LevelCreate, LevelResponse, LevelUpdate
from app.services.level_service import LevelService

router = APIRouter(
    prefix="/levels",
    tags=["Levels"],
)


@router.get("", response_model=list[LevelResponse])
def list_levels(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return LevelService(db).list_levels(current_user.school_id)


@router.get("/{level_id}", response_model=LevelResponse)
def get_level(
    level_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return LevelService(db).get_level(level_id, current_user.school_id)


@router.post(
    "",
    response_model=LevelResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_level(
    data: LevelCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return LevelService(db).create_level(current_user.school_id, data)


@router.put("/{level_id}", response_model=LevelResponse)
def update_level(
    level_id: str,
    data: LevelUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return LevelService(db).update_level(level_id, current_user.school_id, data)


@router.delete("/{level_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_level(
    level_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    LevelService(db).delete_level(level_id, current_user.school_id)
