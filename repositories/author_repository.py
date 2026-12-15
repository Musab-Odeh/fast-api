from sqlalchemy import select
from sqlalchemy.orm import Session

from models import AuthorModel


def get_all_authors(db: Session) -> list[AuthorModel]:
    stmt = select(AuthorModel).order_by(AuthorModel.id)
    return list(db.scalars(stmt).all())


def get_author_by_id(db: Session, author_id: int) -> AuthorModel | None:
    return db.get(AuthorModel, author_id)