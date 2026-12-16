from math import ceil

from sqlalchemy import func, or_, select, update
from sqlalchemy.orm import Session, joinedload

from models import AuthorModel, CategoryModel, PostModel


def _adjust_post_count(db: Session, model, record_id: int, delta: int) -> None:
    if delta >= 0:
        new_count = model.post_count + delta
    else:
        new_count = func.greatest(model.post_count + delta, 0)
    db.execute(update(model).where(model.id == record_id).values(post_count=new_count))


def list_posts(
    db: Session,
    q: str | None = None,
    category_id: int | None = None,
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

    # 2. Filter by category_id
    if category_id is not None:
        stmt = stmt.where(PostModel.category_id == category_id)

    # 3. Filter by author_id
    if author_id is not None:
        stmt = stmt.where(PostModel.author_id == author_id)

    # 4. Count matching rows & calculate safe pagination
    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = db.scalar(count_stmt) or 0
    total_pages = max(1, ceil(total / page_size))
    safe_page = min(page, total_pages)
    offset = (safe_page - 1) * page_size

    # 5. Fetch the page with author & category eager-loaded (prevents N+1 queries)
    page_stmt = (
        stmt.options(joinedload(PostModel.author), joinedload(PostModel.category))
        .order_by(PostModel.created_at.desc(), PostModel.id.desc())
        .offset(offset)
        .limit(page_size)
    )
    items = list(db.scalars(page_stmt).all())
    return items, total, safe_page, total_pages


def get_post_by_id(db: Session, post_id: int) -> PostModel | None:
    stmt = (
        select(PostModel)
        .options(joinedload(PostModel.author), joinedload(PostModel.category))
        .where(PostModel.id == post_id)
    )
    return db.scalar(stmt)


def create_post(
    db: Session,
    *,
    title: str,
    body: str,
    category_id: int,
    author_id: int,
    cover_image: str | None,
    default_cover_fn,
) -> PostModel:
    post = PostModel(
        title=title,
        body=body,
        category_id=category_id,
        author_id=author_id,
        cover_image=cover_image,
    )
    db.add(post)
    db.flush()  # Sends INSERT so Postgres generates post.id before commit

    if not post.cover_image:
        post.cover_image = default_cover_fn(post.id)

    _adjust_post_count(db, AuthorModel, author_id, 1)
    _adjust_post_count(db, CategoryModel, category_id, 1)

    db.commit()
    return get_post_by_id(db, post.id)


def update_post(
    db: Session,
    post: PostModel,
    updates: dict,
    default_cover_fn,
) -> PostModel:
    old_author_id = post.author_id
    old_category_id = post.category_id

    for field, value in updates.items():
        setattr(post, field, value)

    if not post.cover_image:
        post.cover_image = default_cover_fn(post.id)

    if post.author_id != old_author_id:
        _adjust_post_count(db, AuthorModel, old_author_id, -1)
        _adjust_post_count(db, AuthorModel, post.author_id, 1)

    if post.category_id != old_category_id:
        _adjust_post_count(db, CategoryModel, old_category_id, -1)
        _adjust_post_count(db, CategoryModel, post.category_id, 1)

    db.commit()
    return get_post_by_id(db, post.id)


def delete_post(db: Session, post: PostModel) -> None:
    author_id = post.author_id
    category_id = post.category_id
    db.delete(post)
    _adjust_post_count(db, AuthorModel, author_id, -1)
    _adjust_post_count(db, CategoryModel, category_id, -1)
    db.commit()
