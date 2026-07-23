from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm

from sqlalchemy.orm import Session
from app.db.session import get_db
from app.schemas.auth import TokenResponse
from app.services.auth_service import AuthService

from app.dependencies.auth import get_current_user
from app.models.user import User

router = APIRouter(prefix="/auth", tags=["Authentication"])



@router.post("/login", response_model=TokenResponse)
def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    service = AuthService(db)

    tokens = service.login(
        form_data.username,
        form_data.password,
    )

    if not tokens:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password",
        )

    return tokens


@router.get("/me")
def me(
    current_user: User = Depends(get_current_user),
):
    return {
        "id": current_user.id,
        "email": current_user.email,
        "first_name": current_user.first_name,
        "last_name": current_user.last_name,
        "school_id": current_user.school_id,
        "is_superuser": current_user.is_superuser,
    }
