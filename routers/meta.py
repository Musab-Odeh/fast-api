from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database import get_db
from schemas.meta import AuthorsResponse, CategoriesResponse
from services import meta_service

router = APIRouter(tags=["Metadata"])


@router.get("/authors", response_model=AuthorsResponse)
def list_authors(db: Session = Depends(get_db)):
    return meta_service.get_authors(db)


@router.get("/categories", response_model=CategoriesResponse)
def list_categories():
    return meta_service.get_categories()