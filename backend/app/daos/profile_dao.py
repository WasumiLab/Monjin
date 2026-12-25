from typing import Any

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.time import utcnow
from app.daos import owner
from app.models import Assessment, Profile


def get(db: Session, user_id: int) -> Profile | None:
    return db.scalars(select(Profile).where(owner.owned_by(Profile, user_id))).first()


def save(db: Session, user_id: int, values: dict[str, Any]) -> None:
    # One statement: with a read before it, two first saves at the same moment would collide.
    values = {**values, "updated_at": utcnow()}
    db.execute(
        insert(Profile)
        .values(user_id=user_id, **values)
        .on_conflict_do_update(index_elements=[Profile.user_id], set_=values)
    )


def newest_assessments(db: Session, user_id: int) -> list[Assessment]:
    newest = (
        select(func.max(Assessment.id)).where(owner.owned_by(Assessment, user_id)).group_by(Assessment.skill)
    )
    return list(db.scalars(select(Assessment).where(Assessment.id.in_(newest)).order_by(Assessment.skill)))
