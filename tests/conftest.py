import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from config import DATABASE_URL
from database import Base, get_db
from main import app
from models import AuthorModel, CategoryModel, PostModel

# Strips "/devblog" from DATABASE_URL so it works with both
# localhost (your terminal) and db (Docker Compose)
SERVER_URL = DATABASE_URL.rsplit("/", 1)[0]
TEST_DB = "devblog_test"


@pytest.fixture(scope="session")
def test_engine():
    """Create a temporary Postgres database once for the whole test run, then drop it."""
    # CREATE/DROP DATABASE cannot run inside a transaction block
    admin_engine = create_engine(f"{SERVER_URL}/postgres", isolation_level="AUTOCOMMIT")

    with admin_engine.connect() as conn:
        conn.execute(text(f"DROP DATABASE IF EXISTS {TEST_DB} WITH (FORCE)"))
        conn.execute(text(f"CREATE DATABASE {TEST_DB}"))

    engine = create_engine(f"{SERVER_URL}/{TEST_DB}")
    Base.metadata.create_all(engine)

    yield engine

    # Teardown: close all pooled connections before dropping the database
    engine.dispose()
    with admin_engine.connect() as conn:
        conn.execute(text(f"DROP DATABASE IF EXISTS {TEST_DB} WITH (FORCE)"))
    admin_engine.dispose()


@pytest.fixture
def seed(test_engine):
    """Reset all tables and insert deterministic sample data before every test."""
    with test_engine.begin() as conn:
        conn.execute(
            text("TRUNCATE TABLE posts, authors, categories RESTART IDENTITY CASCADE")
        )

    Session = sessionmaker(bind=test_engine)
    with Session.begin() as session:
        author_1 = AuthorModel(name="Emily", role="Frontend developer", post_count=2)
        author_2 = AuthorModel(name="Musab", role="Full-stack developer", post_count=1)
        cat_css = CategoryModel(name="CSS", post_count=2)
        cat_react = CategoryModel(name="React", post_count=1)
        session.add_all([author_1, author_2, cat_css, cat_react])
        session.flush()

        session.add_all(
            [
                PostModel(
                    title="CSS Grid tips",
                    body="A practical guide to CSS Grid layouts.",
                    category_id=cat_css.id,
                    author_id=author_1.id,
                ),
                PostModel(
                    title="Grid vs Flexbox",
                    body="When to choose Grid and when to choose Flexbox.",
                    category_id=cat_css.id,
                    author_id=author_1.id,
                ),
                PostModel(
                    title="React hooks",
                    body="Understanding useState and useEffect cleanly.",
                    category_id=cat_react.id,
                    author_id=author_2.id,
                ),
            ]
        )


@pytest.fixture
def client(test_engine, seed):
    """Provide a FastAPI TestClient wired to the temporary test database."""
    TestSession = sessionmaker(bind=test_engine, autoflush=False, autocommit=False)

    def override_get_db():
        db = TestSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()