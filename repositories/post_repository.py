import json

from config import POSTS_FILE
from schemas.post import PostRecord


def read_posts() -> list[PostRecord]:
    if not POSTS_FILE.exists():
        return []
    raw_posts = json.loads(POSTS_FILE.read_text(encoding="utf-8"))
    return [PostRecord.model_validate(item) for item in raw_posts]


def write_posts(posts: list[PostRecord]) -> None:
    payload = [post.model_dump() for post in posts]
    POSTS_FILE.write_text(
        json.dumps(payload, indent=2, default=str) + "\n",
        encoding="utf-8",
    )