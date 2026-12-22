from fastapi import APIRouter, Depends, Path, Query, Request, status
from sqlalchemy.orm import Session
from core.dependencies import require_approved_user, require_author
from models import UserModel
from database import get_db
from schemas.post import PostCreate, PostPage, PostRead, PostUpdate
from services import post_service
from core.limiter import limiter

router = APIRouter(prefix="/posts", tags=["Posts"])


@router.get("", response_model=PostPage)
@limiter.limit("10/minute")
def list_posts(
    request: Request,
    q: str | None = None,
    category: str | None = None,
    category_id: str | None = None,
    author_id: str | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(6, ge=1, le=100),
    db: Session = Depends(get_db),
    _: UserModel = Depends(require_approved_user),
):
    return post_service.list_posts(
        db=db,
        q=q,
        category=category,
        category_id=category_id,
        author_id=author_id,
        page=page,
        page_size=page_size,
    )


@router.get("/{post_id}", response_model=PostRead)
def get_post(
    post_id: int = Path(..., gt=0),
    db: Session = Depends(get_db),
    _: UserModel = Depends(require_approved_user),
):
    return post_service.get_post(db, post_id)


@router.post("", response_model=PostRead, status_code=status.HTTP_201_CREATED)
def create_post(
    post: PostCreate,
    db: Session = Depends(get_db),
    current_author: UserModel = Depends(require_author),
):
    return post_service.create_post(db, post, author_id=current_author.id)


@router.patch("/{post_id}", response_model=PostRead)
def update_post(
    post_update: PostUpdate,
    post_id: int = Path(..., gt=0),
    db: Session = Depends(get_db),
    current_author: UserModel = Depends(require_author),
):
    return post_service.update_post(db, post_id, post_update, current_author.id)


@router.delete("/{post_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_post(
    post_id: int = Path(..., gt=0),
    db: Session = Depends(get_db),
    current_author: UserModel = Depends(require_author),
):
    post_service.delete_post(db, post_id, current_author.id)