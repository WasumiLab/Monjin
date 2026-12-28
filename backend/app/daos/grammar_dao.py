from typing import Any

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.daos import owner
from app.models import GrammarAnswer, GrammarCard


def cards(db: Session, user_id: int) -> dict[str, GrammarCard]:
    return {
        c.exercise: c for c in db.scalars(select(GrammarCard).where(owner.owned_by(GrammarCard, user_id)))
    }


def newest_answers(db: Session, user_id: int, limit: int, exercise: str | None = None) -> list[GrammarAnswer]:
    """The newest first, of all exercises or of one."""
    where = [owner.owned_by(GrammarAnswer, user_id)]
    if exercise:
        where.append(GrammarAnswer.exercise == exercise)
    return list(
        db.scalars(select(GrammarAnswer).where(*where).order_by(GrammarAnswer.id.desc()).limit(limit))
    )


def save_card(db: Session, user_id: int, exercise: str, values: dict[str, Any]) -> None:
    db.execute(
        insert(GrammarCard)
        .values(user_id=user_id, exercise=exercise, **values)
        .on_conflict_do_update(index_elements=[GrammarCard.user_id, GrammarCard.exercise], set_=values)
    )
