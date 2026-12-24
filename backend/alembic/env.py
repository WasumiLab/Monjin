"""Alembic environment. Tests pass their own database in `config.attributes["url"]`."""

from alembic import context

from app import models  # noqa: F401  (registers every table)
from app.core.config import settings
from app.core.db import Base, make_engine

engine = make_engine(context.config.attributes.get("url") or settings.db_url)
with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata)
    # One transaction around all of them: an update that fails leaves the database as it was.
    with context.begin_transaction():
        context.run_migrations()
engine.dispose()
