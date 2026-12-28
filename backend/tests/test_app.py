import shutil
from urllib.parse import urlsplit

import pytest
from alembic import command
from alembic.script import ScriptDirectory
from sqlalchemy import inspect, text
from sqlalchemy.exc import OperationalError

from app.core import backups, migrations
from app.core.config import REPO_ROOT, Settings, settings
from app.core.db import Base, make_engine


@pytest.mark.parametrize(
    ("headers", "status"),
    [
        ({}, 200),
        ({"origin": "http://127.0.0.1:8771"}, 200),
        ({"origin": "http://localhost:8771"}, 200),
        ({"origin": "https://evil.example.com"}, 403),
        ({"origin": "null"}, 403),
        ({"origin": "http://127.0.0.1:3000"}, 403),
        ({"sec-fetch-site": "same-origin"}, 200),
        ({"sec-fetch-site": "cross-site"}, 403),
        ({"sec-fetch-site": "same-site"}, 403),
        ({"host": "evil.example.com"}, 400),
    ],
)
def test_only_our_own_pages_get_in(client, headers, status):
    assert client.get("/api/health", headers=headers).status_code == status


@pytest.mark.parametrize(
    ("given", "address", "https"),
    [
        ("", "http://127.0.0.1:8771", False),
        ("https://Monjin.example.com/", "https://monjin.example.com", True),
        ("https://monjin.example.com:443", "https://monjin.example.com", True),
        ("https://monjin.example.com:8443", "https://monjin.example.com:8443", True),
        ("http://localhost:9000", "http://localhost:9000", False),
    ],
)
def test_the_address_on_a_server(given, address, https):
    found = Settings(public_url=given, frontend_port=8771)
    assert (found.address, found.https) == (address, https)
    assert address in found.origins and (not given or len(found.origins) == 1)
    assert urlsplit(address).hostname in found.hosts


@pytest.mark.parametrize(
    "given",
    ["http://monjin.example.com", "monjin.example.com", "https://a.example.com/x", "https://門.example.com"],
)
def test_an_address_that_would_be_unsafe_or_wrong(given):
    with pytest.raises(ValueError):
        Settings(public_url=given)


def test_migrations_match_the_models(empty_db):
    url = settings.url_of(empty_db)
    command.upgrade(migrations.alembic_config(url), "head")
    command.check(migrations.alembic_config(url))
    assert migrations.is_current(url)


def test_every_primary_key_is_the_one_of_the_model(engine):
    """Alembic neither writes nor checks a change of a primary key."""
    found = inspect(engine)
    for table in Base.metadata.sorted_tables:
        assert found.get_pk_constraint(table.name)["constrained_columns"] == [
            c.name for c in table.primary_key
        ]


def test_down_and_up_again(empty_db):
    cfg = migrations.alembic_config(settings.url_of(empty_db))
    command.upgrade(cfg, "head")
    command.downgrade(cfg, "base")
    assert not migrations.is_current(settings.url_of(empty_db))
    command.upgrade(cfg, "head")


def test_a_crash_is_not_mistaken_for_a_lost_connection(client, monkeypatch):
    monkeypatch.setattr("app.daos.vocab_dao.counts", lambda *_: 1 / 0)
    res = client.get("/api/vocab/stats")
    assert res.status_code == 500 and "terminal" in res.json()["detail"]


def test_no_page_with_scripts_from_elsewhere(client):
    assert [client.get(p).status_code for p in ("/docs", "/redoc", "/openapi.json")] == [404, 404, 404]


class Refused(Exception):
    """As psycopg raises it: with PostgreSQL's code, or without one when nobody answered."""

    def __init__(self, sqlstate):
        self.sqlstate = sqlstate


@pytest.mark.parametrize(
    ("code", "status", "hint"), [(None, 503, "Docker"), ("57P01", 503, "Docker"), ("54000", 500, "terminal")]
)
def test_only_a_database_that_is_down_blames_docker(client, monkeypatch, code, status, hint):
    def refuse(*_):
        raise OperationalError("SELECT 1", {}, Refused(code))

    monkeypatch.setattr("app.daos.vocab_dao.counts", refuse)
    res = client.get("/api/vocab/stats")
    assert res.status_code == status and hint in res.json()["detail"]


def query(db_name: str, sql: str) -> list[tuple]:
    engine = make_engine(settings.url_of(db_name))
    try:
        with engine.begin() as conn:
            result = conn.execute(text(sql))
            return [tuple(row) for row in result] if result.returns_rows else []
    finally:
        engine.dispose()


# From this one on, a deck and a word need an owner.
OWNERS = "8d0b9ee25e8a"


@pytest.fixture
def filled_at(empty_db):
    """Brings a database to a given migration and puts a word in it. A test can then run the next one."""

    def fill(revision, owned=True):
        command.upgrade(migrations.alembic_config(settings.url_of(empty_db)), revision)
        column, value = ("user_id, ", "1, ") if owned else ("", "")
        if owned:
            query(
                empty_db,
                "INSERT INTO user_account (id, name, password_hash, is_admin, created_at)"
                " VALUES (1, 'hana', '', false, now())",
            )
        query(
            empty_db,
            f"INSERT INTO anki_mapping ({column}id, deck, note_type, word_field, meaning_field, created_at)"
            f" VALUES ({value}1, 'Deck', 'Type', 'Word', 'Meaning', now())",
        )
        query(
            empty_db,
            f"INSERT INTO vocab ({column}id, mapping_id, anki_note_id, word, meaning, state, interval_days,"
            f" reps, lapses, suspended) VALUES ({value}1, 1, 10, '水', 'water', 'new', 0, 0, 0, false)",
        )
        return empty_db

    return fill


COLUMNS = "SELECT table_name, column_name FROM information_schema.columns WHERE table_schema = 'public'"
BROKEN = """
import sqlalchemy as sa
from alembic import op
def upgrade():
    op.add_column("vocab", sa.Column("note", sa.String()))
    op.execute("DELETE FROM vocab")
    1 / 0
"""


def test_rows_without_an_owner_stop_the_update(filled_at):
    db = filled_at("233cfe3d9cbb", owned=False)
    before = sorted(query(db, COLUMNS))
    with pytest.raises(RuntimeError, match="Nothing was changed"):
        command.upgrade(migrations.alembic_config(settings.url_of(db)), OWNERS)
    assert sorted(query(db, COLUMNS)) == before
    assert query(db, "SELECT word FROM vocab") == [("水",)]


def test_a_point_that_was_finished_before_marks_existed_has_one(filled_at):
    db = filled_at("bcf1cb9ff161")
    query(
        db,
        "INSERT INTO user_account (id, name, password_hash, is_admin, created_at)"
        " VALUES (2, 'kenji', '', false, now())",
    )
    learning, review, relearning = 1, 2, 3
    for user, exercise, state in [
        (1, "janai/choose-not", review),
        (1, "janai/topic", relearning),  # finished once, then forgotten
        (1, "janai/not-order", review),
        (1, "janai/write-not", review),
        (1, "doko/topic", review),
        (2, "janai/choose-not", review),
        (2, "janai/topic", review),
        (2, "janai/not-order", review),
        (2, "janai/write-not", learning),
    ]:
        query(
            db,
            "INSERT INTO grammar_card (user_id, exercise, state, stability, difficulty, due, last_review,"
            f" answers) VALUES ({user}, '{exercise}', {state}, 1, 5, now(), '2026-12-26 10:00+00', 2)",
        )
    command.upgrade(migrations.alembic_config(settings.url_of(db)), "5c1e7a90d2f4")
    marks = query(db, "SELECT user_id, part, exercises, earned_at::date::text FROM grammar_mark")
    ids = ["choose-not", "topic", "not-order", "write-not"]
    assert marks == [(1, "janai/polite", ids, "2026-12-26")]
    assert query(db, "SELECT count(*) FROM grammar_card") == [(9,)]


def test_the_start_says_why_it_stops(filled_at, tmp_path, monkeypatch):
    db = filled_at("233cfe3d9cbb", owned=False)
    monkeypatch.setattr(settings, "db_name", db)
    monkeypatch.setattr(settings, "local_dir", tmp_path)
    with pytest.raises(SystemExit, match="Nothing was changed"):
        migrations.main([])


def test_a_failing_migration_leaves_nothing_behind(filled_at, tmp_path):
    db = filled_at("head")
    shutil.copytree(REPO_ROOT / "backend" / "alembic", tmp_path / "alembic")
    cfg = migrations.alembic_config(settings.url_of(db))
    cfg.set_main_option("script_location", str(tmp_path / "alembic"))
    head = ScriptDirectory.from_config(cfg).get_current_head()
    (tmp_path / "alembic/versions/next.py").write_text(
        BROKEN + f"revision = 'next'\ndown_revision = {head!r}\n"
    )
    before = sorted(query(db, COLUMNS))
    with pytest.raises(ZeroDivisionError):
        command.upgrade(cfg, "head")
    assert sorted(query(db, COLUMNS)) == before
    assert query(db, "SELECT word FROM vocab") == [("水",)]


@pytest.fixture
def in_use(filled_at, tmp_path, monkeypatch):
    """Monjin set to a database with one word in it and to an own folder for backups."""
    db = filled_at("head")
    monkeypatch.setattr(settings, "db_name", db)
    monkeypatch.setattr(settings, "local_dir", tmp_path)
    return db


def test_going_back_to_a_backup_twice(in_use, tmp_path):
    backups.dump(in_use, tmp_path / "backups/b.dump")
    kept = []
    try:
        for word in ("火", "木"):
            query(in_use, f"UPDATE vocab SET word = '{word}'")
            kept.append(backups.restore(tmp_path / "backups/b.dump"))
            assert query(in_use, "SELECT word FROM vocab") == [("水",)]
            assert query(kept[-1], "SELECT word FROM vocab") == [(word,)]
        assert migrations.is_current()
    finally:
        for name in kept:
            migrations.drop(name)


# So few bytes that the table of contents is still complete, and only the data at the end is not.
CUT = 40


def test_a_backup_that_breaks_off_changes_nothing(in_use, tmp_path):
    whole = backups.dump(in_use, tmp_path / "backups/b.dump").read_bytes()
    (tmp_path / "backups/short.dump").write_bytes(whole[:-CUT])
    with pytest.raises(SystemExit, match="Nothing was changed"):
        backups.main(["short.dump"])
    assert query(in_use, "SELECT word FROM vocab") == [("水",)]
    assert query("postgres", f"SELECT 1 FROM pg_database WHERE datname = '{in_use}_restoring'") == []


def test_going_back_while_monjin_runs_changes_nothing(in_use, tmp_path):
    backups.dump(in_use, tmp_path / "backups/b.dump")
    running = make_engine(settings.db_url)
    with running.connect(), pytest.raises(SystemExit, match="Stop it first"):
        backups.main(["b.dump"])
    running.dispose()
    assert query(in_use, "SELECT word FROM vocab") == [("水",)]


@pytest.mark.parametrize("failure", ["no such database", "the file breaks off"])
def test_a_failed_backup_is_not_kept(in_use, tmp_path, monkeypatch, failure):
    if failure == "no such database":
        name = "monjin_test_missing"
    else:
        name, real = in_use, backups.in_container

        def breaks_off(*command, stdin=None, stdout=None):
            real(*command, stdin=stdin, stdout=stdout)
            if stdout:
                stdout.truncate(stdout.seek(0, 2) - CUT)

        monkeypatch.setattr(backups, "in_container", breaks_off)
    with pytest.raises(RuntimeError, match="Nothing was changed"):
        backups.dump(name, tmp_path / "backups/b.dump")
    assert list((tmp_path / "backups").iterdir()) == []


def test_only_the_oldest_backups_of_a_series_go(tmp_path):
    for day in range(100, 100 + backups.KEEP + 2):
        (tmp_path / f"monjin-{day}.dump").touch()
    (tmp_path / "update-001.dump").touch()
    backups.prune(tmp_path, "monjin-*.dump")
    left = {p.name for p in tmp_path.iterdir()}
    assert "update-001.dump" in left and "monjin-101.dump" not in left and "monjin-102.dump" in left


def test_starting_updates_the_database_and_backs_it_up(empty_db, tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "local_dir", tmp_path)
    monkeypatch.setattr(settings, "db_name", empty_db)
    folder = tmp_path / "backups"
    migrations.main([])
    assert migrations.is_current() and not folder.exists()
    migrations.main([])
    migrations.main([])
    assert [p.name[:7] for p in folder.iterdir()] == ["monjin-"]

    # As if a newer version of Monjin brought one more migration.
    updated = []

    def upgrade(*_):
        updated.append(len(list(folder.glob("update-*-next.dump"))))

    monkeypatch.setattr(migrations, "_heads", lambda _: ("next",))
    monkeypatch.setattr(command, "upgrade", upgrade)
    migrations.main([])
    assert updated == [1]  # the backup was there first


def test_a_lost_database_never_pushes_out_the_backups(empty_db, tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "local_dir", tmp_path)
    monkeypatch.setattr(settings, "db_name", empty_db)
    (tmp_path / "backups").mkdir()
    (tmp_path / "backups/monjin-20260101.dump").touch()
    with pytest.raises(SystemExit, match="monjin-20260101.dump"):
        migrations.main([])
    assert query(empty_db, COLUMNS) == []


def test_a_database_from_a_newer_version_is_left_alone(in_use, tmp_path):
    query(in_use, "UPDATE alembic_version SET version_num = 'newer'")
    with pytest.raises(SystemExit, match="newer version"):
        migrations.main([])
    assert not (tmp_path / "backups").exists()


@pytest.mark.parametrize("name", ["monjin", "postgres", "my_monjin_test"])
def test_a_database_with_real_data_is_never_dropped(name, monkeypatch):
    monkeypatch.setattr(migrations, "on_server", lambda: pytest.fail("connected"))
    with pytest.raises(ValueError):
        migrations.recreate(name)
