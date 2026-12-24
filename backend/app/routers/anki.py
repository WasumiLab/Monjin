from collections.abc import Iterator
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.anki.client import AnkiClient
from app.core.db import get_db
from app.daos import vocab_dao
from app.models import AnkiMapping, SyncRun
from app.schemas.anki import AnkiStatus, MappingIn, MappingOut, NoteTypeOut, SyncOut
from app.services import anki_service

router = APIRouter(prefix="/anki", tags=["anki"])


def get_anki() -> Iterator[AnkiClient]:
    client = AnkiClient()
    try:
        yield client
    finally:
        client.close()


Db = Annotated[Session, Depends(get_db)]
Anki = Annotated[AnkiClient, Depends(get_anki)]


@router.get("/status")
def status(anki: Anki) -> AnkiStatus:
    return anki_service.status(anki)


@router.get("/decks")
def decks(anki: Anki) -> list[str]:
    return anki.decks()


@router.get("/note-types")
def note_types(anki: Anki, deck: Annotated[str, Query(min_length=1)]) -> list[NoteTypeOut]:
    return anki_service.note_types(anki, deck)


@router.get("/mappings", response_model=list[MappingOut])
def mappings(db: Db) -> list[AnkiMapping]:
    return vocab_dao.mappings(db)


@router.put("/mappings", response_model=MappingOut)
def save_mapping(db: Db, data: MappingIn) -> AnkiMapping:
    return anki_service.save_mapping(db, data)


@router.delete("/mappings/{mapping_id}", status_code=204)
def delete_mapping(db: Db, mapping_id: int) -> None:
    anki_service.delete_mapping(db, mapping_id)


@router.post("/sync", response_model=SyncOut)
def sync(db: Db, anki: Anki) -> SyncRun:
    return anki_service.sync(db, anki)
