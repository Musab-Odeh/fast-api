from datetime import datetime
from typing import Literal, get_args

from pydantic import BaseModel, ConfigDict, Field, field_validator

from schemas.meta import Author

Category = Literal["CSS", "React", "Testing", "TypeScript", "Performance", "Career"]
CATEGORIES: list[str] = list(get_args(Category))


class PostBase(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(min_length=3, max_length=120)
    body: str = Field(min_length=1)
    category: Category
    author_id: int = Field(gt=0)
    cover_image: str | None = None

    @field_validator("cover_image")
    @classmethod
    def empty_cover_to_none(cls, value: str | None) -> str | None:
        return value if value else None


class PostCreate(PostBase):
    pass


class PostUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    title: str | None = Field(default=None, min_length=3, max_length=120)
    body: str | None = Field(default=None, min_length=1)
    category: Category | None = None
    author_id: int | None = Field(default=None, gt=0)
    cover_image: str | None = None

    @field_validator("cover_image")
    @classmethod
    def empty_cover_to_none(cls, value: str | None) -> str | None:
        return value if value else None


class PostRecord(PostBase):
    """Exact shape stored in posts.json."""
    id: int
    created_at: datetime


class PostRead(PostRecord):
    """Shape returned by the API (includes full author & fallback cover)."""
    cover_image: str
    author: Author | None = None


class PostPage(BaseModel):
    items: list[PostRead]
    total: int
    page: int
    page_size: int
    total_pages: int