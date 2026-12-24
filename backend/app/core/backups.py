"""Backups of the database as files in local/backups/. To go back to one:

python -m app.core.backups <file name>
"""

import subprocess
import sys
from datetime import date, datetime
from pathlib import Path
from typing import IO

from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from app.core.config import REPO_ROOT, settings
from app.core.db import on_server

KEEP = 20


def in_container(*command: str, stdin: IO[bytes] | None = None, stdout: IO[bytes] | None = None) -> None:
    """The tools in the container always fit the server. pg_dump refuses a server newer than itself."""
    subprocess.run(
        ["docker", "compose", "exec", "-T", "db", *command],
        cwd=REPO_ROOT,
        check=True,
        stdin=stdin or subprocess.DEVNULL,
        stdout=stdout or subprocess.DEVNULL,
    )


def dump(db_name: str, target: Path) -> Path:
    """The file gets its name only once it is complete and readable."""
    target.parent.mkdir(parents=True, exist_ok=True)
    draft = target.with_suffix(".tmp")
    try:
        with draft.open("wb") as out:
            in_container("pg_dump", "-U", "monjin", "--format=custom", db_name, stdout=out)
        with draft.open("rb") as written:
            # Reads all of it. The table of contents alone would also be fine in a file that breaks off.
            in_container("pg_restore", "--file=/dev/null", stdin=written)
    except BaseException as e:
        draft.unlink(missing_ok=True)
        if isinstance(e, subprocess.CalledProcessError):
            raise RuntimeError(f"The backup of {db_name} failed. Nothing was changed.") from e
        raise
    return draft.replace(target)


def _drop(half_restored: str) -> None:
    in_container("dropdb", "-U", "monjin", "--force", "--if-exists", half_restored)


def restore(file: Path) -> str:
    """Put the content of a backup in place of the current database, which is kept under the name returned.
    The backup is read into a new database first, so one that can't be read changes nothing."""
    name = settings.db_name
    new, old = f"{name}_restoring", f"{name}_before_{datetime.now():%Y%m%d_%H%M%S_%f}"
    try:
        _drop(new)
        in_container("createdb", "-U", "monjin", new)
        with file.open("rb") as backup:
            in_container("pg_restore", "-U", "monjin", "--exit-on-error", "-d", new, stdin=backup)
        with on_server() as conn, conn.begin():
            conn.execute(text(f'ALTER DATABASE "{name}" RENAME TO "{old}"'))
            conn.execute(text(f'ALTER DATABASE "{new}" RENAME TO "{name}"'))
    except BaseException:
        _drop(new)
        raise
    return old


def newest() -> Path | None:
    files = (settings.local_dir / "backups").glob("*.dump")
    return max(files, key=lambda f: f.stat().st_mtime, default=None)


def prune(folder: Path, pattern: str) -> None:
    for old in sorted(folder.glob(pattern))[:-KEEP]:
        old.unlink()


def before_update(version: str) -> None:
    """A series of its own, so repeated attempts can't push out the daily backups. With the time, because a
    second update on the same day starts from other data."""
    _keep(f"update-{datetime.now():%Y%m%d-%H%M%S}-{version}.dump", "update-*.dump")


def daily() -> None:
    name = f"monjin-{date.today():%Y%m%d}.dump"
    if not (settings.local_dir / "backups" / name).exists():
        _keep(name, "monjin-*.dump")


def _keep(name: str, series: str) -> None:
    folder = settings.local_dir / "backups"
    print(f"Backup: {dump(settings.db_name, folder / name)}")
    prune(folder, series)


def main(args: list[str]) -> None:
    folder = settings.local_dir / "backups"
    if len(args) != 1 or not (folder / args[0]).is_file():
        found = "\n  ".join(sorted(f.name for f in folder.glob("*.dump"))) or "none"
        sys.exit(f"Name one of the backups in {folder}:\n  {found}")
    try:
        old = restore(folder / args[0])
    except subprocess.CalledProcessError:
        sys.exit("The backup couldn't be read. The reason is above. Nothing was changed.")
    except OperationalError as e:
        sys.exit(f"Nothing was changed. Is Monjin still running? Stop it first.\n{e.orig}")
    print(f"Restored. The database from before is kept as {old}.")


if __name__ == "__main__":
    main(sys.argv[1:])
