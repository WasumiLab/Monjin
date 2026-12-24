from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.schemas.profile import KanaCheckIn, KanaCheckOut, ProfileIn, ProfileOut, Script
from app.services import kana, profile_service

router = APIRouter(prefix="/profile", tags=["profile"])
Db = Annotated[Session, Depends(get_db)]


@router.get("")
def get_profile(db: Db) -> ProfileOut:
    return profile_service.get(db)


@router.put("")
def save_profile(db: Db, data: ProfileIn) -> ProfileOut:
    return profile_service.save(db, data)


@router.get("/kana-check")
def draw_kana(script: Annotated[list[Script], Query(min_length=1, max_length=2)]) -> list[str]:
    return kana.draw(list(dict.fromkeys(script)))


@router.post("/kana-check")
def check_kana(db: Db, data: KanaCheckIn) -> KanaCheckOut:
    return profile_service.check_kana(db, data)
