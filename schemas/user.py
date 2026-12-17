from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from models.user import UserRole, UserStatus


class AuthorPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int = Field(gt=0)
    name: str = Field(min_length=1)
    job_title: str | None = None
    role: UserRole
    post_count: int = Field(default=0, ge=0)


class AuthorsResponse(BaseModel):
    authors: list[AuthorPublic]


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int = Field(gt=0)
    name: str
    email: EmailStr
    job_title: str | None = None
    role: UserRole
    status: UserStatus
    post_count: int = Field(default=0, ge=0)
    created_at: datetime


class UsersResponse(BaseModel):
    users: list[UserRead]
    
class UserStatusUpdate(BaseModel):
    status: UserStatus