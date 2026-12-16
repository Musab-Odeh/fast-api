from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from schemas.author import Author
from schemas.category import Category


class PostBase(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(min_length=3, max_length=120)
    body: str = Field(min_length=1)
    category_id: int = Field(gt=0)
    author_id: int = Field(gt=0)
    cover_image: str | None = Field(default=None, max_length=500)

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
    category_id: int | None = Field(default=None, gt=0)
    author_id: int | None = Field(default=None, gt=0)
    cover_image: str | None = Field(default=None, max_length=500)

    @field_validator("cover_image")
    @classmethod
    def empty_cover_to_none(cls, value: str | None) -> str | None:
        return value if value else None

    @model_validator(mode="after")
    def reject_null_required_fields(self) -> "PostUpdate":
        non_nullable = ("title", "body", "category_id", "author_id")
        for field_name in non_nullable:
            if field_name in self.model_fields_set and getattr(self, field_name) is None:
                raise ValueError(f"{field_name} cannot be null")
        return self


class PostRead(PostBase):
    """Shape returned by the API (includes full author, category & fallback cover)."""

    id: int
    created_at: datetime
    cover_image: str
    author: Author | None = None
    category: Category | None = None


class PostPage(BaseModel):
    items: list[PostRead]
    total: int
    page: int
    page_size: int
    total_pages: int