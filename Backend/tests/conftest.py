import os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from app.main import app
from models.migration_run import MigrationRun  # noqa: F401
from models.project import Project  # noqa: F401
from models.user import User  # noqa: F401


TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    "sqlite:///./test_pivot.db",
)

connect_args = (
    {"check_same_thread": False}
    if TEST_DATABASE_URL.startswith("sqlite")
    else {}
)

test_engine = create_engine(
    TEST_DATABASE_URL,
    pool_pre_ping=True,
    connect_args=connect_args,
)

TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=test_engine,
)

if TEST_DATABASE_URL.startswith("sqlite"):
    Base.metadata.create_all(bind=test_engine)


def _clean_tables(db):
    if TEST_DATABASE_URL.startswith("sqlite"):
        db.execute(text("DELETE FROM migration_runs"))
        db.execute(text("DELETE FROM projects"))
        db.execute(text("DELETE FROM users"))
    else:
        db.execute(
            text(
                "TRUNCATE TABLE migration_runs, projects, users "
                "RESTART IDENTITY CASCADE"
            )
        )
    db.commit()


@pytest.fixture
def db_session():
    db = TestingSessionLocal()
    try:
        _clean_tables(db)
        yield db
    finally:
        db.rollback()
        _clean_tables(db)
        db.close()


@pytest.fixture
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
