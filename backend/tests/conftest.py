import pytest
from alembic import command
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from app.anki.client import AnkiClient
from app.core import migrations
from app.core.db import get_db, make_engine
from app.main import app
from app.routers.anki import get_anki
from tests.fake_anki import FakeAnki


@pytest.fixture
def db_url(tmp_path):
    """An own database per test, built by the real migrations. Never the learner's."""
    url = f"sqlite:///{tmp_path / 'test.db'}"
    command.upgrade(migrations.alembic_config(url), "head")
    return url


@pytest.fixture
def anki():
    return FakeAnki()


@pytest.fixture
def client(db_url, anki):
    engine = make_engine(db_url)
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
    engine.dispose()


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
