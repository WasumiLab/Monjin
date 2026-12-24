import shutil
import sqlite3

import pytest
from alembic import command
from alembic.script import ScriptDirectory

from app.core import migrations
from app.core.config import REPO_ROOT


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


def test_migrations_match_the_models(db_url):
    command.check(migrations.alembic_config(db_url))
    assert migrations.is_current(db_url)


def test_down_and_up_again(db_url):
    cfg = migrations.alembic_config(db_url)
    command.downgrade(cfg, "base")
    assert not migrations.is_current(db_url)
    command.upgrade(cfg, "head")


def test_a_crash_is_not_mistaken_for_a_lost_connection(client, monkeypatch):
    monkeypatch.setattr("app.daos.vocab_dao.counts", lambda _: 1 / 0)
    res = client.get("/api/vocab/stats")
    assert res.status_code == 500 and "terminal" in res.json()["detail"]


def test_no_page_with_scripts_from_elsewhere(client):
    assert [client.get(p).status_code for p in ("/docs", "/redoc")] == [404, 404]


@pytest.fixture
def scratch_migrations(tmp_path):
    """A copy of the migrations to which a test can add its own."""
    shutil.copytree(REPO_ROOT / "backend" / "alembic", tmp_path / "alembic")
    url = f"sqlite:///{tmp_path / 'scratch.db'}"
    cfg = migrations.alembic_config(url)
    cfg.set_main_option("script_location", str(tmp_path / "alembic"))
    command.upgrade(cfg, "head")
    head = ScriptDirectory.from_config(cfg).get_current_head()

    def add(body: str):
        code = (
            f"import sqlalchemy as sa\nfrom alembic import op\nrevision = 'next'\ndown_revision = {head!r}\n"
        )
        (tmp_path / "alembic/versions/next.py").write_text(f"{code}def upgrade():\n{body}", encoding="utf-8")
        return cfg

    db = sqlite3.connect(tmp_path / "scratch.db")
    db.execute(
        "INSERT INTO anki_mapping VALUES (1, 'Deck', 'Type', 'Word', NULL, 'Meaning', '2026-01-01 00:00:00')"
    )
    db.execute("INSERT INTO vocab VALUES (1, 1, 10, '水', 'みず', 'water', 'new', 0, 0, 0, 0)")
    db.commit()
    yield add, db
    db.close()


REBUILD = """
    with op.batch_alter_table("anki_mapping", recreate="always") as batch:
        batch.add_column(sa.Column("note", sa.String(), nullable=True))
"""


def test_rebuilding_a_table_keeps_its_rows_and_the_rows_pointing_to_it(scratch_migrations):
    add, db = scratch_migrations
    command.upgrade(add(REBUILD), "head")
    assert db.execute("SELECT deck, note FROM anki_mapping").fetchall() == [("Deck", None)]
    assert db.execute("SELECT word FROM vocab").fetchall() == [("水",)]


def test_a_failing_migration_leaves_nothing_behind(scratch_migrations):
    add, db = scratch_migrations
    before = list(db.iterdump())
    with pytest.raises(ZeroDivisionError):
        command.upgrade(add(REBUILD + "    1 / 0\n"), "head")
    assert list(db.iterdump()) == before


def test_backup_has_what_is_still_in_the_wal(tmp_path):
    db = tmp_path / "x.db"
    conn = sqlite3.connect(db)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("CREATE TABLE t (a)")
    conn.execute("INSERT INTO t VALUES (1)")
    conn.commit()
    copy = sqlite3.connect(migrations.backup(db, tmp_path / "backups/b.db"))
    assert copy.execute("SELECT a FROM t").fetchall() == [(1,)]
    copy.close()
    conn.close()


def test_a_broken_backup_is_not_kept(tmp_path):
    db = tmp_path / "x.db"
    db.write_bytes(b"not a database" * 100)
    with pytest.raises(sqlite3.DatabaseError):
        migrations.backup(db, tmp_path / "backups/b.db")
    assert list((tmp_path / "backups").iterdir()) == []


def test_only_the_oldest_backups_of_a_series_go(tmp_path):
    for day in range(100, 100 + migrations.KEEP_BACKUPS + 2):
        (tmp_path / f"monjin-{day}.db").touch()
    (tmp_path / "update-001.db").touch()
    migrations.prune(tmp_path, "monjin-*.db")
    left = {p.name for p in tmp_path.iterdir()}
    assert "update-001.db" in left and "monjin-101.db" not in left and "monjin-102.db" in left


def test_starting_updates_the_database_and_backs_it_up(tmp_path, monkeypatch):
    monkeypatch.setattr(migrations.settings, "local_dir", tmp_path)
    migrations.main()
    assert migrations.is_current() and not (tmp_path / "backups").exists()
    migrations.main()
    migrations.main()
    assert len(list((tmp_path / "backups").glob("monjin-*.db"))) == 1
    command.downgrade(migrations.alembic_config(), "base")
    migrations.main()
    assert len(list((tmp_path / "backups").glob("update-*.db"))) == 1 and migrations.is_current()
