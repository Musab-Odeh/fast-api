import pytest
from sqlalchemy import text


def make_post_payload(**overrides):
    payload = {
        "title": "New CSS post",
        "body": "Learning CSS container queries.",
        "category_id": 1,
        "author_id": 2,
    }
    payload.update(overrides)
    return payload


# --- GET /posts ---


def test_list_posts_returns_seeded_posts(client):
    res = client.get("/posts")
    data = res.json()

    assert res.status_code == 200
    assert data["total"] == 3
    assert data["page"] == 1
    assert data["page_size"] == 6
    assert data["total_pages"] == 1
    assert len(data["items"]) == 3
    assert data["items"][0]["category"]["name"] in {"CSS", "React"}
    assert data["items"][0]["author"]["name"] in {"Emily", "Musab"}


def test_list_posts_search_by_title_body_and_whitespace(client):
    by_title = client.get("/posts", params={"q": "flexbox"})
    assert by_title.status_code == 200
    assert by_title.json()["total"] == 1
    assert by_title.json()["items"][0]["title"] == "Grid vs Flexbox"

    by_body = client.get("/posts", params={"q": "usestate"})
    assert by_body.status_code == 200
    assert by_body.json()["total"] == 1
    assert by_body.json()["items"][0]["title"] == "React hooks"

    blank_query = client.get("/posts", params={"q": "   "})
    assert blank_query.status_code == 200
    assert blank_query.json()["total"] == 3

    no_match = client.get("/posts", params={"q": "does-not-exist-xyz"})
    assert no_match.status_code == 200
    assert no_match.json()["total"] == 0
    assert no_match.json()["items"] == []
    assert no_match.json()["total_pages"] == 1


def test_list_posts_filters_by_category_name_and_id(client):
    by_name = client.get("/posts", params={"category": "css"})
    assert by_name.status_code == 200
    assert by_name.json()["total"] == 2
    assert all(p["category"]["name"] == "CSS" for p in by_name.json()["items"])

    by_id = client.get("/posts", params={"category_id": "2"})
    assert by_id.status_code == 200
    assert by_id.json()["total"] == 1
    assert by_id.json()["items"][0]["category"]["name"] == "React"

    matching_both = client.get("/posts", params={"category": "CSS", "category_id": "1"})
    assert matching_both.status_code == 200
    assert matching_both.json()["total"] == 2

    all_categories = client.get("/posts", params={"category": "all", "category_id": "all"})
    assert all_categories.status_code == 200
    assert all_categories.json()["total"] == 3


def test_list_posts_filters_by_author_id(client):
    author_1 = client.get("/posts", params={"author_id": "1"})
    assert author_1.status_code == 200
    assert author_1.json()["total"] == 2
    assert all(p["author"]["id"] == 1 for p in author_1.json()["items"])

    author_2 = client.get("/posts", params={"author_id": "2"})
    assert author_2.status_code == 200
    assert author_2.json()["total"] == 1
    assert author_2.json()["items"][0]["title"] == "React hooks"

    all_authors = client.get("/posts", params={"author_id": "all"})
    assert all_authors.status_code == 200
    assert all_authors.json()["total"] == 3


@pytest.mark.parametrize(
    "params, expected_detail",
    [
        ({"category": "NonExistent"}, "Invalid category"),
        (
            {"category": "CSS", "category_id": "2"},
            "Conflicting category and category_id filters",
        ),
        ({"category_id": "0"}, "category_id must be a positive integer"),
        ({"category_id": "-1"}, "category_id must be a positive integer"),
        ({"category_id": "abc"}, "category_id must be a positive integer"),
        ({"author_id": "0"}, "author_id must be a positive integer"),
        ({"author_id": "-1"}, "author_id must be a positive integer"),
        ({"author_id": "abc"}, "author_id must be a positive integer"),
    ],
)
def test_list_posts_invalid_filters_return_400(client, params, expected_detail):
    res = client.get("/posts", params=params)

    assert res.status_code == 400
    assert expected_detail in res.json()["detail"]


def test_list_posts_pagination_and_clamping(client):
    page_1 = client.get("/posts", params={"page": 1, "page_size": 2}).json()
    assert page_1["total"] == 3
    assert page_1["page"] == 1
    assert page_1["total_pages"] == 2
    assert len(page_1["items"]) == 2

    page_2 = client.get("/posts", params={"page": 2, "page_size": 2}).json()
    assert page_2["total"] == 3
    assert page_2["page"] == 2
    assert page_2["total_pages"] == 2
    assert len(page_2["items"]) == 1

    clamped = client.get("/posts", params={"page": 99, "page_size": 2}).json()
    assert clamped["page"] == 2
    assert len(clamped["items"]) == 1


@pytest.mark.parametrize(
    "params",
    [{"page": 0}, {"page_size": 0}, {"page_size": 101}],
)
def test_list_posts_invalid_pagination_is_422(client, params):
    res = client.get("/posts", params=params)

    assert res.status_code == 422


def test_list_posts_when_empty(client, test_engine):
    with test_engine.begin() as conn:
        conn.execute(
            text("TRUNCATE TABLE posts, authors, categories RESTART IDENTITY CASCADE")
        )

    res = client.get("/posts")

    assert res.status_code == 200
    assert res.json() == {
        "items": [],
        "total": 0,
        "page": 1,
        "page_size": 6,
        "total_pages": 1,
    }


# --- GET /posts/{post_id} ---


def test_get_post_by_id_returns_post_with_fallback_cover(client):
    res = client.get("/posts/1")
    data = res.json()

    assert res.status_code == 200
    assert data["id"] == 1
    assert data["title"] == "CSS Grid tips"
    assert data["cover_image"] == "https://picsum.photos/seed/devblog-1/800/450"
    assert data["author"]["id"] == 1
    assert data["category"]["id"] == 1


def test_get_post_not_found(client):
    res = client.get("/posts/999")

    assert res.status_code == 404
    assert res.json()["detail"] == "Post not found"


@pytest.mark.parametrize("invalid_id", [0, -1, "abc"])
def test_get_post_invalid_id_is_422(client, invalid_id):
    res = client.get(f"/posts/{invalid_id}")

    assert res.status_code == 422


# --- POST /posts ---


def test_create_post_sets_default_cover_and_increments_counts(client):
    res = client.post("/posts", json=make_post_payload())

    assert res.status_code == 201
    created = res.json()
    post_id = created["id"]
    assert created["cover_image"] == f"https://picsum.photos/seed/devblog-{post_id}/800/450"
    assert created["category"] == {"id": 1, "name": "CSS", "post_count": 3}
    assert created["author"] == {
        "id": 2,
        "name": "Musab",
        "role": "Full-stack developer",
        "post_count": 2,
    }


def test_create_post_preserves_custom_cover_and_strips_blank_cover(client):
    custom_url = "https://example.com/custom.png"
    with_cover = client.post("/posts", json=make_post_payload(cover_image=custom_url))
    assert with_cover.status_code == 201
    assert with_cover.json()["cover_image"] == custom_url

    blank_cover = client.post(
        "/posts", json=make_post_payload(title="Blank cover post", cover_image="   ")
    )
    assert blank_cover.status_code == 201
    blank_id = blank_cover.json()["id"]
    assert (
        blank_cover.json()["cover_image"]
        == f"https://picsum.photos/seed/devblog-{blank_id}/800/450"
    )


def test_create_post_rejects_unknown_category_or_author_without_partial_write(client):
    bad_cat = client.post("/posts", json=make_post_payload(category_id=999))
    assert bad_cat.status_code == 400
    assert "Category with id 999" in bad_cat.json()["detail"]

    bad_author = client.post("/posts", json=make_post_payload(author_id=999))
    assert bad_author.status_code == 400
    assert "Author with id 999" in bad_author.json()["detail"]

    # Confirm no partial writes or count increments occurred
    assert client.get("/posts").json()["total"] == 3
    assert client.get("/categories/1").json()["post_count"] == 2
    assert client.get("/authors/2").json()["post_count"] == 1


@pytest.mark.parametrize(
    "payload",
    [
        {"title": "ab", "body": "Text", "category_id": 1, "author_id": 1},
        {"title": "Valid", "body": "", "category_id": 1, "author_id": 1},
        {"title": "Valid", "body": "Text", "category_id": 0, "author_id": 1},
        {"title": "Valid", "body": "Text", "category_id": 1, "author_id": 0},
        {"title": "Only title"},
    ],
)
def test_create_post_invalid_body_is_422(client, payload):
    res = client.post("/posts", json=payload)

    assert res.status_code == 422


# --- PATCH /posts/{post_id} ---


def test_update_post_content_and_cover_keeps_counts_unchanged(client):
    res = client.patch(
        "/posts/1",
        json={"title": "Updated title", "cover_image": "https://example.com/new.png"},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["title"] == "Updated title"
    assert data["cover_image"] == "https://example.com/new.png"
    assert data["author"]["post_count"] == 2
    assert data["category"]["post_count"] == 2

    reset_cover = client.patch("/posts/1", json={"cover_image": ""})
    assert reset_cover.status_code == 200
    assert (
        reset_cover.json()["cover_image"]
        == "https://picsum.photos/seed/devblog-1/800/450"
    )


def test_update_post_reassigns_author_and_category_and_syncs_counts(client):
    # Post 3 starts under author 2 (Musab, count=1) and category 2 (React, count=1)
    res = client.patch("/posts/3", json={"author_id": 1, "category_id": 1})

    assert res.status_code == 200
    updated = res.json()
    assert updated["author"]["id"] == 1
    assert updated["author"]["post_count"] == 3
    assert updated["category"] == {"id": 1, "name": "CSS", "post_count": 3}
    assert client.get("/authors/2").json()["post_count"] == 0
    assert client.get("/categories/2").json()["post_count"] == 0


def test_update_post_not_found(client):
    res = client.patch("/posts/999", json={"title": "Ghost post"})

    assert res.status_code == 404
    assert res.json()["detail"] == "Post not found"


def test_update_post_rejects_unknown_author_or_category(client):
    bad_author = client.patch("/posts/1", json={"author_id": 999})
    assert bad_author.status_code == 400
    assert "Author with id 999" in bad_author.json()["detail"]

    bad_cat = client.patch("/posts/1", json={"category_id": 999})
    assert bad_cat.status_code == 400
    assert "Category with id 999" in bad_cat.json()["detail"]

    unchanged = client.get("/posts/1").json()
    assert unchanged["author"]["id"] == 1
    assert unchanged["category"]["id"] == 1


def test_update_post_rejects_null_required_field(client):
    res = client.patch("/posts/1", json={"title": None})

    assert res.status_code == 422


# --- DELETE /posts/{post_id} ---


def test_delete_post_decrements_counts_and_removes_post(client):
    res = client.delete("/posts/1")

    assert res.status_code == 204
    assert client.get("/posts/1").status_code == 404
    assert client.get("/authors/1").json()["post_count"] == 1
    assert client.get("/categories/1").json()["post_count"] == 1


def test_delete_post_not_found(client):
    res = client.delete("/posts/999")

    assert res.status_code == 404
    assert res.json()["detail"] == "Post not found"