from sqlalchemy.orm import Session

from repositories import author_repository
from schemas.meta import Author, AuthorsResponse, CategoriesResponse
from schemas.post import CATEGORIES


def get_authors(db: Session) -> AuthorsResponse:
    authors = author_repository.get_all_authors(db)
    return AuthorsResponse(
        authors=[Author.model_validate(a) for a in authors]
    )


def get_categories() -> CategoriesResponse:
    return CategoriesResponse(categories=CATEGORIES)