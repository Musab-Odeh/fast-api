from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field

Category = Literal["CSS", "React", "Testing", "TypeScript", "Performance", "Career"]


class PostCreate(BaseModel):
    title: str = Field(min_length=3, max_length=120)
    body: str = Field(min_length=1)
    category: Category
    author_id: int = Field(gt=0)
    cover_image: str | None = None


class PostUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=120)
    body: str | None = Field(default=None, min_length=1)
    category: Category | None = None
    author_id: int | None = Field(default=None, gt=0)
    cover_image: str | None = None


class PostRead(PostCreate):
    id: int
    created_at: datetime


class PostPage(BaseModel):
    items: list[PostRead]
    total: int
    page: int
    page_size: int