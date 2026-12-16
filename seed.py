import json
from datetime import datetime

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from config import AUTHORS_FILE, POSTS_FILE
from models import AuthorModel, CategoryModel, PostModel


def _sync_sequence(db: Session, table_name: str) -> None:
    """Advance Postgres auto-increment sequence to match the highest existing ID."""
    db.execute(
        text(
            f"SELECT setval(pg_get_serial_sequence('{table_name}', 'id'), "
            f"COALESCE((SELECT MAX(id) FROM {table_name}), 1), true)"
        )
    )


def seed_database(db: Session) -> None:
    # 1. Seed authors only if the table is empty
    has_authors = db.scalar(select(AuthorModel.id).limit(1)) is not None
    if not has_authors and AUTHORS_FILE.exists():
        raw_authors = json.loads(AUTHORS_FILE.read_text(encoding="utf-8"))
        authors = [
            AuthorModel(
                id=item["id"],
                name=item["name"],
                role=item["role"],
            )
            for item in raw_authors
        ]
        db.add_all(authors)
        db.flush()
        _sync_sequence(db, "authors")

    # 2. Seed categories from posts.json if the table is empty
    has_categories = db.scalar(select(CategoryModel.id).limit(1)) is not None
    if not has_categories and POSTS_FILE.exists():
        raw_posts = json.loads(POSTS_FILE.read_text(encoding="utf-8"))
        unique_names = sorted({item["category"] for item in raw_posts})
        db.add_all([CategoryModel(name=name) for name in unique_names])
        db.flush()
        _sync_sequence(db, "categories")

    # 3. Seed posts using category_id looked up by name
    has_posts = db.scalar(select(PostModel.id).limit(1)) is not None
    if not has_posts and POSTS_FILE.exists():
        raw_posts = json.loads(POSTS_FILE.read_text(encoding="utf-8"))
        cat_map = {
            c.name: c.id for c in db.scalars(select(CategoryModel)).all()
        }
        posts = [
            PostModel(
                id=item["id"],
                title=item["title"],
                body=item["body"],
                category_id=cat_map[item["category"]],
                author_id=item["author_id"],
                cover_image=item.get("cover_image"),
                created_at=datetime.fromisoformat(item["created_at"]),
            )
            for item in raw_posts
        ]
        db.add_all(posts)
        db.flush()
        _sync_sequence(db, "posts")

        # 4. Sync post_count for authors and categories
        author_counts = dict(
            db.execute(
                select(PostModel.author_id, func.count(PostModel.id)).group_by(PostModel.author_id)
            ).all()
        )
        for author in db.scalars(select(AuthorModel)).all():
            author.post_count = author_counts.get(author.id, 0)

        cat_counts = dict(
            db.execute(
                select(PostModel.category_id, func.count(PostModel.id)).group_by(PostModel.category_id)
            ).all()
        )
        for cat in db.scalars(select(CategoryModel)).all():
            cat.post_count = cat_counts.get(cat.id, 0)

    db.commit()