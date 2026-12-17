from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from core.security import create_access_token, hash_password, verify_password
from models import UserModel, UserStatus
from repositories import user_repository
from schemas.auth import AuthResponse, LoginRequest, RegisterRequest
from schemas.user import UserRead


def _build_auth_response(user: UserModel) -> AuthResponse:
    token = create_access_token(
        user_id=user.id,
        role=user.role.value,
        status=user.status.value,
        token_version=user.token_version,
    )
    return AuthResponse(
        access_token=token,
        user=UserRead.model_validate(user),
    )


def register(db: Session, payload: RegisterRequest) -> AuthResponse:
    existing = user_repository.get_user_by_email(db, payload.email)
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        )

    user = user_repository.create_user(
        db,
        name=payload.name,
        email=payload.email,
        hashed_password=hash_password(payload.password),
        role=payload.role,
        job_title=payload.job_title,
        status=UserStatus.PENDING,
    )
    return _build_auth_response(user)


def login(db: Session, payload: LoginRequest) -> AuthResponse:
    user = user_repository.get_user_by_email(db, payload.email)
    if user is None or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    return _build_auth_response(user)


def logout(db: Session, current_user: UserModel) -> None:
    user_repository.increment_token_version(db, current_user)