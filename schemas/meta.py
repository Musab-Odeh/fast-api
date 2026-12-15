from pydantic import BaseModel, ConfigDict, Field


class Author(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int = Field(gt=0)
    name: str = Field(min_length=1)
    role: str = Field(min_length=1)
    post_count: int = Field(default=0, ge=0)


class AuthorsResponse(BaseModel):
    authors: list[Author]


class CategoriesResponse(BaseModel):
    categories: list[str]