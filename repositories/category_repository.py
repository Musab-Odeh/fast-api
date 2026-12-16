from sqlalchemy import func, select
from sqlalchemy.orm import Session

from models import CategoryModel


def get_all_categories(db: Session) -> list[CategoryModel]:
    stmt = select(CategoryModel).order_by(CategoryModel.name)
    return list(db.scalars(stmt).all())


def get_category_by_id(db: Session, category_id: int) -> CategoryModel | None:
    return db.get(CategoryModel, category_id)


def get_category_by_name(db: Session, name: str) -> CategoryModel | None:
    stmt = select(CategoryModel).where(
        func.lower(CategoryModel.name) == name.strip().lower()
    )
    return db.scalar(stmt)
