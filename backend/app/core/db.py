"""Engine and sessions."""

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime

from sqlalchemy import Connection, DateTime, Engine, MetaData, create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings


class Base(DeclarativeBase):
    type_annotation_map = {datetime: DateTime(timezone=True)}
    # A migration can only change a constraint whose name it knows.
    metadata = MetaData(
        naming_convention={
            "ix": "ix_%(column_0_label)s",
            "uq": "uq_%(table_name)s_%(column_0_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
            "pk": "pk_%(table_name)s",
        }
    )


def make_engine(url: str) -> Engine:
    # pool_pre_ping: after a restart of the database, the first requests would otherwise get dead connections.
    # The time zone is the one PostgreSQL answers in. It stores the same moment in any case.
    # hide_parameters: an error in the log would otherwise show the learner's words or a password hash.
    return create_engine(
        url,
        pool_pre_ping=True,
        hide_parameters=True,
        connect_args={"connect_timeout": 5, "options": "-c timezone=UTC"},
    )


@contextmanager
def on_server() -> Iterator[Connection]:
    """For statements about whole databases, which can't come from inside the one they are about."""
    engine = make_engine(settings.url_of("postgres"))
    try:
        with engine.connect() as conn:
            yield conn
    finally:
        engine.dispose()


engine = make_engine(settings.db_url)
session_maker = sessionmaker(engine, expire_on_commit=False)


def get_db() -> Iterator[Session]:
    with session_maker() as session:
        yield session
