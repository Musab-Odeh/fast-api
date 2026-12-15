from math import ceil

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from models import PostModel


def list_posts(
    db: Session,
    q: str | None = None,
    category: str | None = None,
    author_id: int | None = None,
    page: int = 1,
    page_size: int = 6,
) -> tuple[list[PostModel], int, int, int]:
    stmt = select(PostModel)

    # 1. Search by title or body (PostgreSQL case-insensitive ILIKE)
    if q:
        pattern = f"%{q}%"
        stmt = stmt.where(
            or_(
                PostModel.title.ilike(pattern),
                PostModel.body.ilike(pattern),
            )
        )

    # 2. Filter by category
    if category:
        stmt = stmt.where(PostModel.category == category)

    # 3. Filter by author_id
    if author_id is not None:
        stmt = stmt.where(PostModel.author_id == author_id)

    # 4. Count matching rows & calculate safe pagination
    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = db.scalar(count_stmt) or 0
    total_pages = max(1, ceil(total / page_size))
    safe_page = min(page, total_pages)
    offset = (safe_page - 1) * page_size

    # 5. Fetch the page with authors eager-loaded (prevents N+1 queries)
    page_stmt = (
        stmt.options(joinedload(PostModel.author))
        .order_by(PostModel.created_at.desc(), PostModel.id.desc())
        .offset(offset)
        .limit(page_size)
    )
    items = list(db.scalars(page_stmt).all())
    return items, total, safe_page, total_pages


def get_post_by_id(db: Session, post_id: int) -> PostModel | None:
    stmt = (
        select(PostModel)
        .options(joinedload(PostModel.author))
        .where(PostModel.id == post_id)
    )
    return db.scalar(stmt)


def create_post(
    db: Session,
    *,
    title: str,
    body: str,
    category: str,
    author_id: int,
    cover_image: str | None,
    default_cover_fn,
) -> PostModel:
    post = PostModel(
        title=title,
        body=body,
        category=category,
        author_id=author_id,
        cover_image=cover_image,
    )
    db.add(post)
    db.flush()  # Sends INSERT so Postgres generates post.id before commit

    if not post.cover_image:
        post.cover_image = default_cover_fn(post.id)

    db.commit()
    return get_post_by_id(db, post.id)


def update_post(
    db: Session,
    post: PostModel,
    updates: dict,
    default_cover_fn,
) -> PostModel:
    for field, value in updates.items():
        setattr(post, field, value)

    if not post.cover_image:
        post.cover_image = default_cover_fn(post.id)

    db.commit()
    return get_post_by_id(db, post.id)


def delete_post(db: Session, post: PostModel) -> None:
    db.delete(post)
    db.commit()