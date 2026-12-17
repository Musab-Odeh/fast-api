from fastapi import APIRouter, Depends, Path
from sqlalchemy.orm import Session

from database import get_db
from schemas.category import CategoriesResponse, Category
from services import category_service
from core.dependencies import require_approved_user

router = APIRouter(
    prefix="/categories",
    tags=["Categories"],
    dependencies=[Depends(require_approved_user)])


@router.get("", response_model=CategoriesResponse)
def list_categories(db: Session = Depends(get_db)):
    return category_service.list_categories(db)


@router.get("/{category_id}", response_model=Category)
def get_category(category_id: int = Path(..., gt=0), db: Session = Depends(get_db)):
    return category_service.get_category(db, category_id)