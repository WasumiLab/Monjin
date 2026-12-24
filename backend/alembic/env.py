"""Alembic environment. Tests pass their own database in `config.attributes["url"]`."""

from alembic import context
from sqlalchemy import event

from app import models  # noqa: F401  (registers every table)
from app.core.config import settings
from app.core.db import Base, make_engine

url = context.config.attributes.get("url") or settings.db_url

engine = make_engine(url)
with engine.connect() as connection:
    # For most changes SQLite needs a copy of the table, and then drops the old one. With foreign keys
    # on, that would delete the rows pointing to it. The switch has no effect inside a transaction.
    connection.exec_driver_sql("PRAGMA foreign_keys=OFF")
    connection.commit()

    # Python's driver doesn't open a transaction before CREATE or ALTER by itself. Without one, a
    # migration that fails halfway would stay half applied.
    @event.listens_for(engine, "begin")
    def _begin(conn) -> None:
        conn.exec_driver_sql("BEGIN")

    context.configure(
        connection=connection,
        target_metadata=Base.metadata,
        compare_type=True,
        render_as_batch=True,
        transactional_ddl=True,
    )
    with context.begin_transaction():
        context.run_migrations()
engine.dispose()
