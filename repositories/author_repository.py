import json

from config import AUTHORS_FILE
from schemas.meta import Author


def read_authors() -> list[Author]:
    if not AUTHORS_FILE.exists():
        return []
    raw_authors = json.loads(AUTHORS_FILE.read_text(encoding="utf-8"))
    return [Author.model_validate(item) for item in raw_authors]