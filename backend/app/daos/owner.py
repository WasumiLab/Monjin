"""Whose rows a query may touch."""

from sqlalchemy import ColumnElement, func, select
from sqlalchemy.orm import Session

from app.models import Owned

# Any fixed numbers: they keep these locks apart from each other and from others in the same database.
_WORDS, _GRAMMAR = 1, 2


def owned_by(model: type[Owned], user_id: int) -> ColumnElement[bool]:
    """The one filter for the owner. Call it as `owner.owned_by`: tests/test_isolation.py takes it away and
    checks that every query depending on it is noticed."""
    return model.user_id == user_id


def lock_words(db: Session, user_id: int) -> bool:
    """Decks and words of one user, until the end of the transaction. False if something else changes them."""
    return bool(db.scalar(select(func.pg_try_advisory_xact_lock(_WORDS, user_id))))


def lock_grammar(db: Session, user_id: int) -> None:
    """What changes the progress of one user happens one after the other. Ends with the transaction."""
    db.execute(select(func.pg_advisory_xact_lock(_GRAMMAR, user_id)))
