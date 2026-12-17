from fastapi import APIRouter, Depends, Path
from sqlalchemy.orm import Session

from database import get_db
from schemas.user import AuthorPublic, AuthorsResponse
from services import user_service
from core.dependencies import require_approved_user

router = APIRouter(
    prefix="/authors",
    tags=["Authors"],
    dependencies=[Depends(require_approved_user)])


@router.get("", response_model=AuthorsResponse)
def list_authors(db: Session = Depends(get_db)):
    return user_service.get_authors(db)


@router.get("/{author_id}", response_model=AuthorPublic)
def get_author(author_id: int = Path(..., gt=0), db: Session = Depends(get_db)):
    return user_service.get_author(db, author_id)