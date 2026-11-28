import os
import sys
from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine

# Put backend/ on sys.path so the `app` package is importable, and provide
# a fallback POSTGRES_URL so app.database.db (which creates its engine at
# import time) can be imported without a .env file. Tests never connect to
# a real database: get_session is overridden below.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault(
    "POSTGRES_URL",
    "postgresql+psycopg2://postgres:postgres@localhost:5432/postgres",
)

from app.database.db import get_session  # noqa: E402
from app.main import app  # noqa: E402

# In-memory SQLite, shared across sessions via a single connection, so
# data persists across the separate Session per request.
test_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)


def override_get_session() -> Generator[Session, None, None]:
    with Session(test_engine) as session:
        yield session


app.dependency_overrides[get_session] = override_get_session


@pytest.fixture(autouse=True)
def database() -> Generator[None, None, None]:
    """Fresh database schema for every test."""
    SQLModel.metadata.create_all(test_engine)
    yield
    SQLModel.metadata.drop_all(test_engine)


@pytest.fixture()
def client() -> TestClient:
    return TestClient(app)
