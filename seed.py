import json
from datetime import datetime

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from config import AUTHORS_FILE, POSTS_FILE
from models import AuthorModel, PostModel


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

    # 2. Seed posts only if the table is empty
    has_posts = db.scalar(select(PostModel.id).limit(1)) is not None
    if not has_posts and POSTS_FILE.exists():
        raw_posts = json.loads(POSTS_FILE.read_text(encoding="utf-8"))
        posts = [
            PostModel(
                id=item["id"],
                title=item["title"],
                body=item["body"],
                category=item["category"],
                author_id=item["author_id"],
                cover_image=item.get("cover_image"),
                created_at=datetime.fromisoformat(item["created_at"]),
            )
            for item in raw_posts
        ]
        db.add_all(posts)
        db.flush()
        _sync_sequence(db, "posts")

        # 3. Sync post_count for every author based on seeded posts
        counts = dict(
            db.execute(
                select(PostModel.author_id, func.count(PostModel.id)).group_by(PostModel.author_id)
            ).all()
        )
        for author in db.scalars(select(AuthorModel)).all():
            author.post_count = counts.get(author.id, 0)

    db.commit()