from sqlalchemy import text


def test_welcome_returns_message(client):
    res = client.get("/")

    assert res.status_code == 200
    assert res.json() == {"message": "Welcome to Dev-Blog"}


def test_list_authors_returns_seeded_authors(client):
    res = client.get("/authors")
    data = res.json()

    assert res.status_code == 200
    assert "authors" in data
    assert len(data["authors"]) == 2
    assert data["authors"][0] == {
        "id": 1,
        "name": "Emily",
        "role": "Frontend developer",
        "post_count": 2,
    }


def test_get_author_by_id(client):
    res = client.get("/authors/1")

    assert res.status_code == 200
    assert res.json() == {
        "id": 1,
        "name": "Emily",
        "role": "Frontend developer",
        "post_count": 2,
    }


def test_get_author_not_found(client):
    res = client.get("/authors/999")

    assert res.status_code == 404
    assert res.json()["detail"] == "Author not found"


def test_list_authors_when_empty(client, test_engine):
    with test_engine.begin() as conn:
        conn.execute(
            text("TRUNCATE TABLE posts, authors, categories RESTART IDENTITY CASCADE")
        )

    res = client.get("/authors")

    assert res.status_code == 200
    assert res.json() == {"authors": []}
