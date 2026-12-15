from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from config import DATABASE_URL

# 1. The Engine: manages the pool of connections to PostgreSQL
engine = create_engine(DATABASE_URL)

# 2. The Session factory: produces a fresh Session per API request
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


# 3. The Base class: all ORM models inherit from this so SQLAlchemy tracks them
class Base(DeclarativeBase):
    pass


# 4. FastAPI dependency: opens a session for a request and guarantees it closes
def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()