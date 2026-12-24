from sqlalchemy.orm import Session

from app.daos import profile_dao
from app.exceptions import MonjinError
from app.models import Assessment, Profile
from app.schemas.profile import AssessmentOut, KanaCheckIn, KanaCheckOut, ProfileFields, ProfileIn, ProfileOut
from app.services import kana


def _measured(db: Session) -> list[AssessmentOut]:
    return [AssessmentOut.model_validate(a) for a in profile_dao.newest_assessments(db)]


def get(db: Session) -> ProfileOut:
    row = profile_dao.get(db)
    return ProfileOut(stated=ProfileFields.model_validate(row) if row else None, measured=_measured(db))


def save(db: Session, data: ProfileIn) -> ProfileOut:
    row = profile_dao.get(db)
    if row is None:
        db.add(Profile(id=1, **data.model_dump()))
    else:
        for key, value in data.model_dump().items():
            setattr(row, key, value)
    db.commit()
    return get(db)


def check_kana(db: Session, data: KanaCheckIn) -> KanaCheckOut:
    if len({a.char for a in data.answers}) != len(data.answers):
        raise MonjinError("Each character may only be answered once.")
    if any(kana.script_of(a.char) is None for a in data.answers):
        raise MonjinError("The check only covers the basic kana.")
    results = [kana.grade(a) for a in data.answers]
    for script in kana.TABLES:
        own = [r for r in results if kana.script_of(r.char) == script]
        if own:
            db.add(Assessment(skill=script, correct=sum(r.correct for r in own), total=len(own)))
    db.commit()
    return KanaCheckOut(results=results)
