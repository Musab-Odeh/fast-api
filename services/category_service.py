from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from repositories import category_repository
from schemas.category import CategoriesResponse, Category


def list_categories(db: Session) -> CategoriesResponse:
    categories = category_repository.get_all_categories(db)
    return CategoriesResponse(
        categories=[Category.model_validate(c) for c in categories]
    )


def get_category(db: Session, category_id: int) -> Category:
    category = category_repository.get_category_by_id(db, category_id)
    if category is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Category not found",
        )
    return Category.model_validate(category)