"""Bring the database up to date, with a backup first. Run by scripts/dev.sh: python -m app.core.migrations

--recreate starts with an empty database instead. Only for the demo and the tests.
"""

import sys

from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import text

from app.core import backups
from app.core.config import REPO_ROOT, settings
from app.core.db import make_engine, on_server

# Everything else may hold someone's learning history.
THROWAWAY = ("monjin_demo", "monjin_test")


def alembic_config(url: str | None = None) -> Config:
    cfg = Config(REPO_ROOT / "backend" / "alembic.ini")
    cfg.attributes["url"] = url or settings.db_url
    return cfg


def _heads(cfg: Config) -> tuple[str, ...]:
    return tuple(ScriptDirectory.from_config(cfg).get_heads())


def _version(cfg: Config) -> tuple[str, ...]:
    """The migrations a database has had. Empty for a new one."""
    engine = make_engine(cfg.attributes["url"])
    try:
        with engine.connect() as conn:
            return MigrationContext.configure(conn).get_current_heads()
    finally:
        engine.dispose()


def is_current(url: str | None = None) -> bool:
    cfg = alembic_config(url)
    return _version(cfg) == _heads(cfg)


def drop(db_name: str) -> None:
    if not db_name.startswith(THROWAWAY):
        raise ValueError(f"{db_name} may hold real data and is never dropped.")
    with on_server() as conn:
        # PostgreSQL drops and creates databases only outside a transaction.
        conn.execution_options(isolation_level="AUTOCOMMIT")
        conn.execute(text(f'DROP DATABASE IF EXISTS "{db_name}" WITH (FORCE)'))


def recreate(db_name: str) -> None:
    drop(db_name)
    with on_server() as conn:
        conn.execution_options(isolation_level="AUTOCOMMIT")
        conn.execute(text(f'CREATE DATABASE "{db_name}"'))


def _stop_if_unexpected(cfg: Config, version: tuple[str, ...]) -> None:
    known = {script.revision for script in ScriptDirectory.from_config(cfg).walk_revisions()}
    if set(version) - known:
        sys.exit(
            "The database was updated by a newer version of Monjin, perhaps in another copy of the "
            "repository. Update this copy with git pull, or go back to a backup (README.md)."
        )
    if version:
        return
    if file := backups.newest():
        # Going on would fill the folder with copies of an empty database until the real ones are gone.
        sys.exit(
            f"The database is empty, but there are backups. The newest is {file.name}. Get it back with:\n"
            f"  (cd backend && uv run python -m app.core.backups {file.name})\n"
            f"To start from zero instead, move {file.parent} somewhere else."
        )


def main(args: list[str]) -> None:
    if args == ["--recreate"]:
        recreate(settings.db_name)
    cfg = alembic_config()
    before = _version(cfg)
    if not args:
        _stop_if_unexpected(cfg, before)
        if (sqlite := settings.local_dir / "monjin.db").exists():
            print(f"Note: {sqlite} is from a version of Monjin with another database.")
            print("It is kept, but not used. The note goes away when you move the file somewhere else.")
    pending = before != _heads(cfg)
    if before and pending:
        backups.before_update("_".join(_heads(cfg)))
    if before:
        backups.daily()
    if pending:
        command.upgrade(cfg, "head")
        print("Database updated.")


if __name__ == "__main__":
    main(sys.argv[1:])
