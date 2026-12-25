from sqlalchemy.orm import Session

from app.daos import profile_dao
from app.exceptions import MonjinError
from app.models import Assessment
from app.schemas.profile import AssessmentOut, KanaCheckIn, KanaCheckOut, ProfileFields, ProfileIn, ProfileOut
from app.services import kana


def get(db: Session, user_id: int) -> ProfileOut:
    row = profile_dao.get(db, user_id)
    return ProfileOut(
        stated=ProfileFields.model_validate(row) if row else None,
        measured=[AssessmentOut.model_validate(a) for a in profile_dao.newest_assessments(db, user_id)],
    )


def save(db: Session, user_id: int, data: ProfileIn) -> ProfileOut:
    profile_dao.save(db, user_id, data.model_dump())
    db.commit()
    return get(db, user_id)


def check_kana(db: Session, user_id: int, data: KanaCheckIn) -> KanaCheckOut:
    if len({a.char for a in data.answers}) != len(data.answers):
        raise MonjinError("Each character may only be answered once.")
    if any(kana.script_of(a.char) is None for a in data.answers):
        raise MonjinError("The check only covers the basic kana.")
    results = [kana.grade(a) for a in data.answers]
    for script in kana.TABLES:
        own = [r for r in results if kana.script_of(r.char) == script]
        if own:
            correct = sum(r.correct for r in own)
            db.add(Assessment(user_id=user_id, skill=script, correct=correct, total=len(own)))
    db.commit()
    return KanaCheckOut(results=results)
