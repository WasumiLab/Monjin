"""Bring the database up to date, with a backup first. Run by scripts/dev.sh: python -m app.core.migrations"""

import sqlite3
from datetime import date
from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory

from app.core.config import REPO_ROOT, settings
from app.core.db import make_engine

KEEP_BACKUPS = 20


def alembic_config(url: str | None = None) -> Config:
    cfg = Config(REPO_ROOT / "backend" / "alembic.ini")
    cfg.attributes["url"] = url or settings.db_url
    return cfg


def _heads(cfg: Config) -> tuple[str, ...]:
    return tuple(ScriptDirectory.from_config(cfg).get_heads())


def is_current(url: str | None = None) -> bool:
    cfg = alembic_config(url)
    engine = make_engine(cfg.attributes["url"])
    try:
        with engine.connect() as conn:
            return MigrationContext.configure(conn).get_current_heads() == _heads(cfg)
    finally:
        engine.dispose()


def backup(db: Path, target: Path) -> Path:
    """Copy through SQLite itself: a plain file copy misses what is still in the WAL file.
    The copy gets its name only once it is complete and readable."""
    target.parent.mkdir(parents=True, exist_ok=True)
    draft = target.with_suffix(".tmp")
    draft.unlink(missing_ok=True)
    source, copy = sqlite3.connect(db), sqlite3.connect(draft)
    try:
        source.backup(copy)
        # The copy takes over WAL mode, and would need its own side files to be opened.
        copy.execute("PRAGMA journal_mode=DELETE")
        if copy.execute("PRAGMA quick_check").fetchone() != ("ok",):
            raise RuntimeError(f"The backup of {db} is damaged. Nothing was changed.")
    except BaseException:
        copy.close()
        draft.unlink(missing_ok=True)
        raise
    finally:
        copy.close()
        source.close()
    return draft.replace(target)


def prune(folder: Path, pattern: str) -> None:
    for old in sorted(folder.glob(pattern))[:-KEEP_BACKUPS]:
        old.unlink()


def main() -> None:
    db, folder = settings.db_path, settings.local_dir / "backups"
    db.parent.mkdir(parents=True, exist_ok=True)
    existed = db.exists()
    pending = not is_current()
    today = f"{date.today():%Y%m%d}"
    # Updates have their own series, so repeated attempts can't push out the daily backups.
    if existed and pending:
        target = "_".join(_heads(alembic_config()))
        print(f"Backup: {backup(db, folder / f'update-{today}-{target}.db')}")
        prune(folder, "update-*.db")
    daily = folder / f"monjin-{today}.db"
    if existed and not daily.exists():
        print(f"Backup: {backup(db, daily)}")
        prune(folder, "monjin-*.db")
    if pending:
        command.upgrade(alembic_config(), "head")
        print("Database updated.")


if __name__ == "__main__":
    main()
