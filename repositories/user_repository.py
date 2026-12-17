from sqlalchemy import func, select
from sqlalchemy.orm import Session

from models import UserModel, UserRole, UserStatus


def get_approved_authors(db: Session) -> list[UserModel]:
    stmt = (
        select(UserModel)
        .where(
            UserModel.role == UserRole.AUTHOR,
            UserModel.status == UserStatus.APPROVED,
        )
        .order_by(UserModel.id)
    )
    return list(db.scalars(stmt).all())


def get_all_users(
    db: Session,
    status_filter: UserStatus | None = None,
    role_filter: UserRole | None = None,
) -> list[UserModel]:
    stmt = select(UserModel)
    if status_filter is not None:
        stmt = stmt.where(UserModel.status == status_filter)
    if role_filter is not None:
        stmt = stmt.where(UserModel.role == role_filter)
    stmt = stmt.order_by(UserModel.created_at.desc(), UserModel.id.desc())
    return list(db.scalars(stmt).all())


def get_user_by_id(db: Session, user_id: int) -> UserModel | None:
    return db.get(UserModel, user_id)


def get_user_by_email(db: Session, email: str) -> UserModel | None:
    stmt = select(UserModel).where(
        func.lower(UserModel.email) == email.strip().lower()
    )
    return db.scalar(stmt)


def create_user(
    db: Session,
    *,
    name: str,
    email: str,
    hashed_password: str,
    role: UserRole,
    job_title: str | None = None,
    status: UserStatus = UserStatus.PENDING,
) -> UserModel:
    user = UserModel(
        name=name,
        email=email.strip().lower(),
        hashed_password=hashed_password,
        job_title=job_title,
        role=role,
        status=status,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def update_user_status(
    db: Session,
    user: UserModel,
    new_status: UserStatus,
) -> UserModel:
    user.status = new_status
    if new_status == UserStatus.REJECTED:
        user.token_version += 1  # Immediately invalidates any active tokens
    db.commit()
    db.refresh(user)
    return user


def increment_token_version(db: Session, user: UserModel) -> UserModel:
    user.token_version += 1
    db.commit()
    db.refresh(user)
    return user