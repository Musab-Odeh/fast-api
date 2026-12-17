from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy.orm import Session

from core.dependencies import require_author
from database import get_db
from models import UserModel, UserRole, UserStatus
from schemas.user import UserRead, UsersResponse, UserStatusUpdate
from services import user_service

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("", response_model=UsersResponse)
def list_users(
    status: UserStatus | None = Query(default=None),
    role: UserRole | None = Query(default=None),
    _: UserModel = Depends(require_author),
    db: Session = Depends(get_db),
):
    return user_service.list_users(db, status_filter=status, role_filter=role)


@router.patch("/{user_id}/status", response_model=UserRead)
def update_user_status(
    payload: UserStatusUpdate,
    user_id: int = Path(..., gt=0),
    current_author: UserModel = Depends(require_author),
    db: Session = Depends(get_db),
):
    return user_service.update_user_status(
        db,
        target_user_id=user_id,
        new_status=payload.status,
        acting_author=current_author,
    )