from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from models import UserRole, UserStatus, UserModel
from repositories import user_repository
from schemas.user import AuthorPublic, AuthorsResponse, UserRead, UsersResponse


def get_authors(db: Session) -> AuthorsResponse:
    authors = user_repository.get_approved_authors(db)
    return AuthorsResponse(
        authors=[AuthorPublic.model_validate(a) for a in authors]
    )


def get_author(db: Session, author_id: int) -> AuthorPublic:
    user = user_repository.get_user_by_id(db, author_id)
    if (
        user is None
        or user.role != UserRole.AUTHOR
        or user.status != UserStatus.APPROVED
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Author not found",
        )
    return AuthorPublic.model_validate(user)

def list_users(
    db: Session,
    status_filter: UserStatus | None = None,
    role_filter: UserRole | None = None,
) -> UsersResponse:
    users = user_repository.get_all_users(
        db,
        status_filter=status_filter,
        role_filter=role_filter,
    )
    return UsersResponse(users=[UserRead.model_validate(u) for u in users])


def update_user_status(
    db: Session,
    *,
    target_user_id: int,
    new_status: UserStatus,
    acting_author: UserModel,
) -> UserRead:
    if target_user_id == acting_author.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot change your own approval status",
        )

    if new_status not in (UserStatus.APPROVED, UserStatus.REJECTED):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Status must be either 'approved' or 'rejected'",
        )

    target = user_repository.get_user_by_id(db, target_user_id)
    if target is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    updated = user_repository.update_user_status(db, target, new_status)
    return UserRead.model_validate(updated)