from fastapi import APIRouter
from pydantic import AwareDatetime

from app.content import Part
from app.routers.access import Db, Route, User
from app.schemas.grammar import AnswerIn, AnswerOut, LessonOut, LessonResetIn, PointOut, PointRow
from app.services import grammar_service

router = APIRouter(prefix="/grammar", tags=["grammar"], route_class=Route)


@router.get("")
def points(db: Db, user: User) -> list[PointRow]:
    return grammar_service.points(db, user.id)


@router.get("/{point}")
def point(db: Db, user: User, point: str) -> PointOut:
    return grammar_service.point(db, user.id, point)


@router.get("/{point}/{part}/lesson")
def lesson(db: Db, user: User, point: str, part: Part, since: AwareDatetime | None = None) -> LessonOut:
    """`since` is when the learner began to practise a finished part again."""
    return grammar_service.lesson(db, user.id, point, part, since)


@router.post("/{point}/answers")
def answer(db: Db, user: User, point: str, data: AnswerIn) -> AnswerOut:
    return grammar_service.answer(db, user.id, point, data)


@router.post("/{point}/reset", status_code=204)
def reset(db: Db, user: User, point: str, data: LessonResetIn) -> None:
    grammar_service.reset(db, user.id, point, data)
