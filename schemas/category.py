from pydantic import BaseModel, ConfigDict, Field


class Category(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int = Field(gt=0)
    name: str = Field(min_length=1, max_length=50)
    post_count: int = Field(default=0, ge=0)


class CategoriesResponse(BaseModel):
    categories: list[Category]