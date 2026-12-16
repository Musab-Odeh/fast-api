from fastapi import APIRouter, Depends, Path
from sqlalchemy.orm import Session

from database import get_db
from schemas.author import Author, AuthorsResponse
from services import author_service

router = APIRouter(prefix="/authors", tags=["Authors"])


@router.get("", response_model=AuthorsResponse)
def list_authors(db: Session = Depends(get_db)):
    return author_service.get_authors(db)


@router.get("/{author_id}", response_model=Author)
def get_author(author_id: int = Path(..., gt=0), db: Session = Depends(get_db)):
    return author_service.get_author(db, author_id)
