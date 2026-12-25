from typing import Annotated

from fastapi import APIRouter, Query

from app.routers.access import Db, Route, User
from app.schemas.profile import KanaCheckIn, KanaCheckOut, ProfileIn, ProfileOut, Script
from app.services import kana, profile_service

router = APIRouter(prefix="/profile", tags=["profile"], route_class=Route)


@router.get("")
def get_profile(db: Db, user: User) -> ProfileOut:
    return profile_service.get(db, user.id)


@router.put("")
def save_profile(db: Db, user: User, data: ProfileIn) -> ProfileOut:
    return profile_service.save(db, user.id, data)


@router.get("/kana-check")
def draw_kana(script: Annotated[list[Script], Query(min_length=1, max_length=2)]) -> list[str]:
    return kana.draw(list(dict.fromkeys(script)))


@router.post("/kana-check")
def check_kana(db: Db, user: User, data: KanaCheckIn) -> KanaCheckOut:
    return profile_service.check_kana(db, user.id, data)
