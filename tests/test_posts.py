def test_list_posts_returns_seeded_posts(client):
    res = client.get("/posts")
    data = res.json()

    assert res.status_code == 200
    assert data["total"] == 3
    assert len(data["items"]) == 3
    assert data["items"][0]["category"]["name"] in {"CSS", "React"}
    assert data["items"][0]["author"]["name"] in {"Emily", "Musab"}


def test_list_posts_filters_by_category_name_and_id(client):
    by_name = client.get("/posts", params={"category": "CSS"})
    assert by_name.status_code == 200
    assert by_name.json()["total"] == 2
    assert all(p["category"]["name"] == "CSS" for p in by_name.json()["items"])

    by_id = client.get("/posts", params={"category_id": "2"})
    assert by_id.status_code == 200
    assert by_id.json()["total"] == 1
    assert by_id.json()["items"][0]["category"]["name"] == "React"


def test_list_posts_invalid_category_returns_400(client):
    res = client.get("/posts", params={"category": "NonExistent"})

    assert res.status_code == 400
    assert "Invalid category" in res.json()["detail"]


def test_create_update_delete_post_keeps_post_counts_in_sync(client):
    # Create post under author 2 and category 1 (CSS)
    created_res = client.post(
        "/posts",
        json={
            "title": "New CSS post",
            "body": "Learning CSS container queries.",
            "category_id": 1,
            "author_id": 2,
        },
    )
    assert created_res.status_code == 201
    created = created_res.json()
    post_id = created["id"]
    assert created["category"] == {"id": 1, "name": "CSS", "post_count": 3}
    assert created["author"] == {
        "id": 2,
        "name": "Musab",
        "role": "Full-stack developer",
        "post_count": 2,
    }

    # Move post to author 1 and category 2 (React)
    updated_res = client.patch(
        f"/posts/{post_id}",
        json={"author_id": 1, "category_id": 2},
    )
    assert updated_res.status_code == 200
    updated = updated_res.json()
    assert updated["category"] == {"id": 2, "name": "React", "post_count": 2}
    assert updated["author"]["id"] == 1
    assert updated["author"]["post_count"] == 3
    assert client.get("/categories/1").json()["post_count"] == 2
    assert client.get("/authors/2").json()["post_count"] == 1

    # Delete post and verify counts decrement
    del_res = client.delete(f"/posts/{post_id}")
    assert del_res.status_code == 204
    assert client.get("/categories/2").json()["post_count"] == 1
    assert client.get("/authors/1").json()["post_count"] == 2


def test_create_post_rejects_unknown_category_or_author(client):
    bad_cat = client.post(
        "/posts",
        json={
            "title": "Valid title",
            "body": "Valid body",
            "category_id": 999,
            "author_id": 1,
        },
    )
    assert bad_cat.status_code == 400
    assert "Category with id 999" in bad_cat.json()["detail"]

    bad_author = client.post(
        "/posts",
        json={
            "title": "Valid title",
            "body": "Valid body",
            "category_id": 1,
            "author_id": 999,
        },
    )
    assert bad_author.status_code == 400
    assert "Author with id 999" in bad_author.json()["detail"]


def test_update_post_rejects_null_required_field(client):
    res = client.patch("/posts/1", json={"title": None})
    assert res.status_code == 422
