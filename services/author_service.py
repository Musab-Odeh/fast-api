from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from repositories import author_repository
from schemas.author import Author, AuthorsResponse


def get_authors(db: Session) -> AuthorsResponse:
    authors = author_repository.get_all_authors(db)
    return AuthorsResponse(
        authors=[Author.model_validate(a) for a in authors]
    )


def get_author(db: Session, author_id: int) -> Author:
    author = author_repository.get_author_by_id(db, author_id)
    if author is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Author not found",
        )
    return Author.model_validate(author)
