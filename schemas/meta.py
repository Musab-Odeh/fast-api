from pydantic import BaseModel, Field


class Author(BaseModel):
    id: int = Field(gt=0)
    name: str = Field(min_length=1)
    role: str = Field(min_length=1)


class AuthorsResponse(BaseModel):
    authors: list[Author]


class CategoriesResponse(BaseModel):
    categories: list[str]