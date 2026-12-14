from fastapi import APIRouter

from schemas.meta import AuthorsResponse, CategoriesResponse
from services import meta_service

router = APIRouter(tags=["Metadata"])


@router.get("/authors", response_model=AuthorsResponse)
def list_authors():
    return meta_service.get_authors()


@router.get("/categories", response_model=CategoriesResponse)
def list_categories():
    return meta_service.get_categories()