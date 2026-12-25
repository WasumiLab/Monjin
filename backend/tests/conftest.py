import uuid
from contextlib import contextmanager

import pytest
from alembic import command
from argon2 import PasswordHasher
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import sessionmaker

from app.core import migrations, security
from app.core.config import settings
from app.core.db import Base, get_db, make_engine
from app.main import app
from app.models import UserAccount
from app.services import account_service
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


PASSWORD = "seven green frogs"


@pytest.fixture(autouse=True)
def default_address(monkeypatch):
    """Not what the developer has set in backend/.env."""
    monkeypatch.setattr(settings, "public_url", "")
    monkeypatch.setattr(settings, "frontend_port", 8771)
    monkeypatch.setattr(settings, "db_name", "monjin")


@pytest.fixture(autouse=True)
def quick_passwords(monkeypatch):
    """The real cost of a password check would be most of the time the tests take."""
    quick = PasswordHasher(time_cost=1, memory_cost=8, parallelism=1)
    monkeypatch.setattr(security, "_hasher", quick)
    monkeypatch.setattr(security, "_nobody", quick.hash("nobody"))


@pytest.fixture
def new_session(engine):
    return sessionmaker(engine, expire_on_commit=False)


@pytest.fixture
def browser(new_session):
    """Opens a new browser, signed in to a new account if a name is given."""

    def own_session():
        # One per request, as in the app: with a shared one, a forgotten commit goes unnoticed.
        with new_session() as session:
            yield session

    app.dependency_overrides[get_db] = own_session

    def open_browser(name=None, admin=False):
        # Not entered as a context manager, so the lifespan never looks at the real database.
        opened = TestClient(app, base_url="http://127.0.0.1", raise_server_exceptions=False)
        if name:
            with new_session() as db:
                user = UserAccount(name=name, password_hash=security.hash_password(PASSWORD), is_admin=admin)
                db.add(user)
                _, secret = account_service._open_login(db, user, False, None)
                opened.cookies.set("monjin", secret)
                opened.headers["x-monjin-account"] = str(user.id)
        return opened

    yield open_browser
    app.dependency_overrides.clear()


@pytest.fixture
def client(browser):
    """Signed in as an admin, who may also use the admin endpoints."""
    return browser("hana", admin=True)


MAPPING = {
    "deck": "Test",
    "note_type": "Vocab",
    "word_field": "Expression",
    "reading_field": "Reading",
    "meaning_field": "Meaning",
}


def read_anki(client, anki):
    """What the page sends for a sync, as `sync` in frontend/src/lib/anki.ts puts it together."""
    decks = client.get("/api/anki/mappings").json()
    last = client.get("/api/vocab/stats").json()["last_sync"]
    for deck in decks:
        notes: dict[int, dict] = {}
        wanted = {deck["word_field"], deck["reading_field"], deck["meaning_field"]}
        for c in anki.do_cardsInfo(anki.do_findCards(f'deck:"{deck["deck"]}" note:"{deck["note_type"]}"')):
            fields = {k: v["value"] for k, v in c["fields"].items() if k in wanted}
            note = notes.setdefault(c["note"], {"id": c["note"], "fields": fields, "cards": []})
            note["cards"].append({k: c[k] for k in ("type", "queue", "interval", "reps", "lapses")})
        deck["notes"] = list(notes.values())
    return {"last_sync": last and last["id"], "decks": decks}


@pytest.fixture
def mapped(client):
    assert client.put("/api/anki/mappings", json=MAPPING).status_code == 200
    return client
