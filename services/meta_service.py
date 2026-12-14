from repositories.author_repository import read_authors
from schemas.meta import AuthorsResponse, CategoriesResponse
from schemas.post import CATEGORIES


def get_authors() -> AuthorsResponse:
    return AuthorsResponse(authors=read_authors())


def get_categories() -> CategoriesResponse:
    return CategoriesResponse(categories=CATEGORIES)