from collections.abc import Collection
from typing import Any

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.time import utcnow
from app.daos import owner
from app.models import GrammarAnswer, GrammarCard, GrammarMark


def cards(db: Session, user_id: int) -> dict[str, GrammarCard]:
    # `save_card` writes past the session, which would go on showing a card as it was before.
    found = select(GrammarCard).where(owner.owned_by(GrammarCard, user_id))
    return {c.exercise: c for c in db.scalars(found, execution_options={"populate_existing": True})}


def marks(db: Session, user_id: int) -> dict[str, GrammarMark]:
    return {m.part: m for m in db.scalars(select(GrammarMark).where(owner.owned_by(GrammarMark, user_id)))}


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


def save_mark(db: Session, user_id: int, part: str, exercises: list[str]) -> None:
    """A mark that was earned before keeps its date."""
    db.execute(
        insert(GrammarMark)
        .values(user_id=user_id, part=part, exercises=exercises, earned_at=utcnow())
        .on_conflict_do_update(
            index_elements=[GrammarMark.user_id, GrammarMark.part], set_={"exercises": exercises}
        )
    )


def forget(db: Session, user_id: int, points: Collection[str]) -> None:
    """Cards and marks of these points, also those of exercises that are no longer in the material. The
    answers stay."""
    for model, name in ((GrammarCard, GrammarCard.exercise), (GrammarMark, GrammarMark.part)):
        of_points = func.split_part(name, "/", 1).in_(points)
        db.execute(delete(model).where(owner.owned_by(model, user_id), of_points))
