from datetime import datetime, timezone
from math import ceil

from fastapi import HTTPException, status

from repositories.author_repository import read_authors
from repositories.post_repository import read_posts, write_posts
from schemas.meta import Author
from schemas.post import (
    CATEGORIES,
    PostCreate,
    PostPage,
    PostRead,
    PostRecord,
    PostUpdate,
)


def _default_cover(post_id: int) -> str:
    return f"https://picsum.photos/seed/devblog-{post_id}/800/450"


def _get_author_map() -> dict[int, Author]:
    return {author.id: author for author in read_authors()}


def _enrich_post(post: PostRecord, author_map: dict[int, Author]) -> PostRead:
    data = post.model_dump()
    if not data.get("cover_image"):
        data["cover_image"] = _default_cover(post.id)
    return PostRead(
        **data,
        author=author_map.get(post.author_id),
    )


def _ensure_author_exists(author_id: int, author_map: dict[int, Author]) -> None:
    if author_id not in author_map:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Author with id {author_id} does not exist",
        )


def list_posts(
    q: str | None = None,
    category: str | None = None,
    author_id: str | None = None,
    page: int = 1,
    page_size: int = 6,
) -> PostPage:
    posts = read_posts()
    author_map = _get_author_map()

    # 1. Search by title or body (case-insensitive)
    if q and q.strip():
        query = q.strip().lower()
        posts = [
            p for p in posts
            if query in p.title.lower() or query in p.body.lower()
        ]

    # 2. Filter by category (ignore empty or "all")
    if category and category.strip() and category.strip().lower() != "all":
        clean_category = category.strip()
        if clean_category not in CATEGORIES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid category: {clean_category}",
            )
        posts = [p for p in posts if p.category == clean_category]

    # 3. Filter by author_id (ignore empty or "all")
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
        posts = [p for p in posts if p.author_id == parsed_author_id]

    # 4. Sort newest first
    posts.sort(key=lambda p: p.created_at, reverse=True)

    # 5. Pagination math
    total = len(posts)
    total_pages = max(1, ceil(total / page_size))
    safe_page = min(page, total_pages)
    start = (safe_page - 1) * page_size
    end = start + page_size

    enriched_items = [_enrich_post(p, author_map) for p in posts[start:end]]

    return PostPage(
        items=enriched_items,
        total=total,
        page=safe_page,
        page_size=page_size,
        total_pages=total_pages,
    )


def get_post(post_id: int) -> PostRead:
    posts = read_posts()
    post = next((p for p in posts if p.id == post_id), None)
    if post is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found",
        )
    return _enrich_post(post, _get_author_map())


def create_post(payload: PostCreate) -> PostRead:
    author_map = _get_author_map()
    _ensure_author_exists(payload.author_id, author_map)

    posts = read_posts()
    next_id = max((p.id for p in posts), default=0) + 1
    post_data = payload.model_dump()
    if not post_data.get("cover_image"):
        post_data["cover_image"] = _default_cover(next_id)

    new_post = PostRecord(
        id=next_id,
        created_at=datetime.now(timezone.utc),
        **post_data,
    )
    posts.append(new_post)
    write_posts(posts)
    return _enrich_post(new_post, author_map)


def update_post(post_id: int, payload: PostUpdate) -> PostRead:
    posts = read_posts()
    index = next((i for i, p in enumerate(posts) if p.id == post_id), None)
    if index is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found",
        )

    updates = payload.model_dump(exclude_unset=True)
    author_map = _get_author_map()

    if "author_id" in updates:
        _ensure_author_exists(updates["author_id"], author_map)

    updated_data = posts[index].model_dump() | updates
    if not updated_data.get("cover_image"):
        updated_data["cover_image"] = _default_cover(post_id)

    updated_post = PostRecord.model_validate(updated_data)
    posts[index] = updated_post
    write_posts(posts)
    return _enrich_post(updated_post, author_map)


def delete_post(post_id: int) -> None:
    posts = read_posts()
    remaining = [p for p in posts if p.id != post_id]
    if len(remaining) == len(posts):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found",
        )
    write_posts(remaining)