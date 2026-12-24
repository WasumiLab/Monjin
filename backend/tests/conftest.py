import uuid
from contextlib import contextmanager

import pytest
from alembic import command
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import sessionmaker

from app.anki.client import AnkiClient
from app.core import migrations
from app.core.config import settings
from app.core.db import Base, get_db, make_engine
from app.main import app
from app.routers.anki import get_anki
from tests.fake_anki import FakeAnki


@contextmanager
def own_database():
    # A name of its own per run: two runs at the same time must not empty each other's tables.
    name = f"monjin_test_{uuid.uuid4().hex[:12]}"
    migrations.recreate(name)
    try:
        yield name
    finally:
        migrations.drop(name)


@pytest.fixture
def empty_db():
    """The name of a database without tables, for tests that migrate, break or restore one."""
    with own_database() as name:
        yield name


@pytest.fixture(scope="session")
def _engine():
    """One database for all tests of a process, built by the real migrations. Never the learner's."""
    with own_database() as name:
        command.upgrade(migrations.alembic_config(settings.url_of(name)), "head")
        engine = make_engine(settings.url_of(name))
        yield engine
        engine.dispose()


@pytest.fixture
def engine(_engine):
    yield _engine
    tables = ", ".join(t.name for t in Base.metadata.sorted_tables)
    with _engine.begin() as conn:
        conn.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))


@pytest.fixture
def anki():
    return FakeAnki()


@pytest.fixture
def client(engine, anki):
    new_session = sessionmaker(engine, expire_on_commit=False)

    def own_session():
        # One per request, as in the app: with a shared one, a forgotten commit goes unnoticed.
        with new_session() as session:
            yield session

    app.dependency_overrides[get_db] = own_session
    app.dependency_overrides[get_anki] = lambda: AnkiClient("http://anki.test", anki.transport())
    # Not entered as a context manager, so the lifespan never looks at the real database.
    yield TestClient(app, base_url="http://127.0.0.1", raise_server_exceptions=False)
    app.dependency_overrides.clear()


MAPPING = {
    "deck": "Test",
    "note_type": "Vocab",
    "word_field": "Expression",
    "reading_field": "Reading",
    "meaning_field": "Meaning",
}


@pytest.fixture
def mapped(client):
    assert client.put("/api/anki/mappings", json=MAPPING).status_code == 200
    return client
