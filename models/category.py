from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database import Base

if TYPE_CHECKING:
    from models.post import PostModel


class CategoryModel(Base):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    post_count: Mapped[int] = mapped_column(default=0, server_default="0", nullable=False)

    # One Category -> Many Posts
    posts: Mapped[list[PostModel]] = relationship(back_populates="category")