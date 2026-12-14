from fastapi import APIRouter, Path, Query, status

from schemas.post import PostCreate, PostPage, PostRead, PostUpdate
from services import post_service

router = APIRouter(prefix="/posts", tags=["Posts"])


@router.get("", response_model=PostPage)
def list_posts(
    q: str | None = None,
    category: str | None = None,
    author_id: str | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(6, ge=1, le=100),
):
    return post_service.list_posts(
        q=q,
        category=category,
        author_id=author_id,
        page=page,
        page_size=page_size,
    )


@router.get("/{post_id}", response_model=PostRead)
def get_post(post_id: int = Path(..., gt=0)):
    return post_service.get_post(post_id)


@router.post("", response_model=PostRead, status_code=status.HTTP_201_CREATED)
def create_post(post: PostCreate):
    return post_service.create_post(post)


@router.patch("/{post_id}", response_model=PostRead)
def update_post(post_update: PostUpdate, post_id: int = Path(..., gt=0)):
    return post_service.update_post(post_id, post_update)


@router.delete("/{post_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_post(post_id: int = Path(..., gt=0)):
    post_service.delete_post(post_id)