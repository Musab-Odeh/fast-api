from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from models import PostModel
from repositories import author_repository, post_repository
from schemas.meta import Author
from schemas.post import (
    CATEGORIES,
    PostCreate,
    PostPage,
    PostRead,
    PostUpdate,
)


def _default_cover(post_id: int) -> str:
    return f"https://picsum.photos/seed/devblog-{post_id}/800/450"


def _to_post_read(post: PostModel) -> PostRead:
    return PostRead(
        id=post.id,
        title=post.title,
        body=post.body,
        category=post.category,
        author_id=post.author_id,
        cover_image=post.cover_image or _default_cover(post.id),
        created_at=post.created_at,
        author=Author.model_validate(post.author) if post.author else None,
    )


def _ensure_author_exists(db: Session, author_id: int) -> None:
    if author_repository.get_author_by_id(db, author_id) is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Author with id {author_id} does not exist",
        )


def list_posts(
    db: Session,
    q: str | None = None,
    category: str | None = None,
    author_id: str | None = None,
    page: int = 1,
    page_size: int = 6,
) -> PostPage:
    clean_q = q.strip() if q and q.strip() else None

    clean_category: str | None = None
    if category and category.strip() and category.strip().lower() != "all":
        clean_category = category.strip()
        if clean_category not in CATEGORIES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid category: {clean_category}",
            )

    parsed_author_id: int | None = None
    if author_id and author_id.strip() and author_id.strip().lower() != "all":
        try:
            parsed_author_id = int(author_id.strip())
            if parsed_author_id <= 0:
                raise ValueError
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="author_id must be a positive integer",
            )

    posts, total, safe_page, total_pages = post_repository.list_posts(
        db=db,
        q=clean_q,
        category=clean_category,
        author_id=parsed_author_id,
        page=page,
        page_size=page_size,
    )

    return PostPage(
        items=[_to_post_read(p) for p in posts],
        total=total,
        page=safe_page,
        page_size=page_size,
        total_pages=total_pages,
    )


def get_post(db: Session, post_id: int) -> PostRead:
    post = post_repository.get_post_by_id(db, post_id)
    if post is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found",
        )
    return _to_post_read(post)


def create_post(db: Session, payload: PostCreate) -> PostRead:
    _ensure_author_exists(db, payload.author_id)

    created = post_repository.create_post(
        db,
        title=payload.title,
        body=payload.body,
        category=payload.category,
        author_id=payload.author_id,
        cover_image=payload.cover_image,
        default_cover_fn=_default_cover,
    )
    return _to_post_read(created)


def update_post(db: Session, post_id: int, payload: PostUpdate) -> PostRead:
    post = post_repository.get_post_by_id(db, post_id)
    if post is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found",
        )

    updates = payload.model_dump(exclude_unset=True)
    if "author_id" in updates:
        _ensure_author_exists(db, updates["author_id"])

    updated = post_repository.update_post(
        db,
        post=post,
        updates=updates,
        default_cover_fn=_default_cover,
    )
    return _to_post_read(updated)


def delete_post(db: Session, post_id: int) -> None:
    post = post_repository.get_post_by_id(db, post_id)
    if post is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found",
        )
    post_repository.delete_post(db, post)