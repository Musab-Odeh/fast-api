import pytest
from sqlalchemy import text


def test_list_categories_returns_seeded_categories(client):
    res = client.get("/categories")

    assert res.status_code == 200
    assert res.json() == {
        "categories": [
            {"id": 1, "name": "CSS", "post_count": 2},
            {"id": 2, "name": "React", "post_count": 1},
        ]
    }


def test_get_category_by_id(client):
    res = client.get("/categories/1")

    assert res.status_code == 200
    assert res.json() == {"id": 1, "name": "CSS", "post_count": 2}


def test_get_category_not_found(client):
    res = client.get("/categories/999")

    assert res.status_code == 404
    assert res.json()["detail"] == "Category not found"


@pytest.mark.parametrize("invalid_id", [0, -1, "abc"])
def test_get_category_invalid_id_is_422(client, invalid_id):
    res = client.get(f"/categories/{invalid_id}")

    assert res.status_code == 422


def test_list_categories_when_empty(client, test_engine):
    with test_engine.begin() as conn:
        conn.execute(
            text("TRUNCATE TABLE posts, authors, categories RESTART IDENTITY CASCADE")
        )

    res = client.get("/categories")

    assert res.status_code == 200
    assert res.json() == {"categories": []}