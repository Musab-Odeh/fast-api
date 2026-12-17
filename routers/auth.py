from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from core.dependencies import get_current_user
from core.limiter import limiter
from database import get_db
from models import UserModel
from schemas.auth import AuthResponse, LoginRequest, RegisterRequest
from schemas.user import UserRead
from services import auth_service

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("5/minute")
def register(
    request: Request,
    payload: RegisterRequest,
    db: Session = Depends(get_db),
):
    return auth_service.register(db, payload)


@router.post("/login", response_model=AuthResponse)
@limiter.limit("10/minute")
def login(
    request: Request,
    payload: LoginRequest,
    db: Session = Depends(get_db),
):
    return auth_service.login(db, payload)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    current_user: UserModel = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    auth_service.logout(db, current_user)


@router.get("/me", response_model=UserRead)
def get_me(current_user: UserModel = Depends(get_current_user)):
    return UserRead.model_validate(current_user)