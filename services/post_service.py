from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from models import PostModel, UserRole, UserStatus
from repositories import category_repository, post_repository, user_repository
from schemas.category import Category
from schemas.post import PostCreate, PostPage, PostRead, PostUpdate
from schemas.user import AuthorPublic


def _default_cover(post_id: int) -> str:
    return f"https://picsum.photos/seed/devblog-{post_id}/800/450"


def _to_post_read(post: PostModel) -> PostRead:
    return PostRead(
        id=post.id,
        title=post.title,
        body=post.body,
        category_id=post.category_id,
        author_id=post.author_id,
        cover_image=post.cover_image or _default_cover(post.id),
        created_at=post.created_at,
        author=AuthorPublic.model_validate(post.author) if post.author else None,
        category=Category.model_validate(post.category) if post.category else None,
    )


def _ensure_author_exists(db: Session, author_id: int) -> None:
    user = user_repository.get_user_by_id(db, author_id)
    if user is None or user.role != UserRole.AUTHOR or user.status != UserStatus.APPROVED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Approved author with id {author_id} does not exist",
        )


def _ensure_category_exists(db: Session, category_id: int) -> None:
    if category_repository.get_category_by_id(db, category_id) is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Category with id {category_id} does not exist",
        )


def _parse_positive_int_filter(raw: str | None, field_name: str) -> int | None:
    if not raw or not raw.strip() or raw.strip().lower() == "all":
        return None
    try:
        value = int(raw.strip())
        if value <= 0:
            raise ValueError
        return value
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"{field_name} must be a positive integer",
        )


def list_posts(
    db: Session,
    q: str | None = None,
    category: str | None = None,
    category_id: str | None = None,
    author_id: str | None = None,
    page: int = 1,
    page_size: int = 6,
) -> PostPage:
    clean_q = q.strip() if q and q.strip() else None

    parsed_category_id = _parse_positive_int_filter(category_id, "category_id")

    if category and category.strip() and category.strip().lower() != "all":
        clean_category = category.strip()
        found_category = category_repository.get_category_by_name(db, clean_category)
        if found_category is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid category: {clean_category}",
            )
        if parsed_category_id is not None and parsed_category_id != found_category.id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Conflicting category and category_id filters",
            )
        parsed_category_id = found_category.id

    parsed_author_id = _parse_positive_int_filter(author_id, "author_id")

    posts, total, safe_page, total_pages = post_repository.list_posts(
        db=db,
        q=clean_q,
        category_id=parsed_category_id,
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


def create_post(db: Session, payload: PostCreate, author_id: int) -> PostRead:
    _ensure_author_exists(db, author_id)
    _ensure_category_exists(db, payload.category_id)

    created = post_repository.create_post(
        db,
        title=payload.title,
        body=payload.body,
        category_id=payload.category_id,
        author_id=author_id,
        cover_image=payload.cover_image,
        default_cover_fn=_default_cover,
    )
    return _to_post_read(created)


def update_post(
    db: Session,
    post_id: int,
    payload: PostUpdate,
    current_author_id: int,
) -> PostRead:
    post = post_repository.get_post_by_id(db, post_id)
    if post is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found",
        )
    if post.author_id != current_author_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only update your own posts",
        )

    updates = payload.model_dump(exclude_unset=True)
    if "category_id" in updates:
        _ensure_category_exists(db, updates["category_id"])

    updated = post_repository.update_post(
        db,
        post=post,
        updates=updates,
        default_cover_fn=_default_cover,
    )
    return _to_post_read(updated)


def delete_post(db: Session, post_id: int, current_author_id: int) -> None:
    post = post_repository.get_post_by_id(db, post_id)
    if post is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found",
        )
    if post.author_id != current_author_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only delete your own posts",
        )
    post_repository.delete_post(db, post)