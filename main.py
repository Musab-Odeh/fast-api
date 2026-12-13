import json
from datetime import datetime, timezone
from math import ceil
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware

from schemas import Category, PostCreate, PostPage, PostRead, PostUpdate

DATA_FILE = Path(__file__).resolve().parent / "posts.json"
AUTHORS_FILE = Path(__file__).resolve().parent / "authors.json"


def load_posts() -> list[dict]:
    raw_posts = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    validated = [PostRead.model_validate(item) for item in raw_posts]
    return [item.model_dump() for item in validated]


def load_authors() -> list[dict]:
    if AUTHORS_FILE.exists():
        return json.loads(AUTHORS_FILE.read_text(encoding="utf-8"))
    return [
        {"id": 1, "name": "Emily Johnson"},
        {"id": 2, "name": "Michael Williams"},
        {"id": 3, "name": "Sophia Brown"},
        {"id": 4, "name": "James Davis"},
    ]


POSTS: list[dict] = load_posts()
AUTHORS: list[dict] = load_authors()
CATEGORIES: list[str] = [
    "CSS",
    "React",
    "Testing",
    "TypeScript",
    "Performance",
    "Career",
]

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def save_posts() -> None:
    DATA_FILE.write_text(
        json.dumps(POSTS, indent=2, default=str) + "\n",
        encoding="utf-8",
    )


@app.get("/")
def welcome():
    return {"Welcome to Dev-Blog"}


@app.get("/authors")
def list_authors():
    return {"authors": AUTHORS}


@app.get("/categories")
def list_categories():
    return {"categories": CATEGORIES}


@app.get("/posts", response_model=PostPage)
def list_posts(
    q: str | None = None,
    category: Category | None = None,
    author_id: int | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(6, ge=1, le=100),
):
    filtered = POSTS

    if q is not None and q.strip():
        query = q.strip().lower()
        filtered = [
            p
            for p in filtered
            if query in p["title"].lower() or query in p["body"].lower()
        ]

    if category is not None:
        filtered = [p for p in filtered if p["category"] == category]

    if author_id is not None:
        filtered = [p for p in filtered if p["author_id"] == author_id]

    total = len(filtered)
    total_pages = max(1, ceil(total / page_size))
    safe_page = min(page, total_pages)
    start = (safe_page - 1) * page_size
    end = start + page_size

    return {
        "items": filtered[start:end],
        "total": total,
        "page": safe_page,
        "page_size": page_size,
    }


@app.get("/posts/{post_id}", response_model=PostRead)
def get_post(post_id: int):
    post = next((p for p in POSTS if p["id"] == post_id), None)
    if post is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Post not found"
        )
    return post


@app.post("/posts", response_model=PostRead, status_code=status.HTTP_201_CREATED)
def create_post(post: PostCreate):
    next_id = max((p["id"] for p in POSTS), default=0) + 1
    new_post = PostRead(
        id=next_id,
        created_at=datetime.now(timezone.utc),
        **post.model_dump(),
    )
    post_dict = new_post.model_dump()
    POSTS.append(post_dict)
    save_posts()
    return post_dict


@app.patch("/posts/{post_id}", response_model=PostRead)
def update_post(post_id: int, post_update: PostUpdate):
    post = next((p for p in POSTS if p["id"] == post_id), None)
    if post is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Post not found"
        )

    updates = post_update.model_dump(exclude_unset=True)
    post.update(updates)

    validated = PostRead.model_validate(post).model_dump()
    post.clear()
    post.update(validated)
    save_posts()
    return post