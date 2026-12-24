from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Assessment, Profile


def get(db: Session) -> Profile | None:
    return db.get(Profile, 1)


def newest_assessments(db: Session) -> list[Assessment]:
    newest = select(func.max(Assessment.id)).group_by(Assessment.skill)
    return list(db.scalars(select(Assessment).where(Assessment.id.in_(newest)).order_by(Assessment.skill)))
