from collections.abc import Iterator
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.anki.client import AnkiClient
from app.daos import vocab_dao
from app.models import AnkiMapping, SyncRun
from app.routers.access import Admin, Db, Route, User, admin
from app.schemas.anki import AnkiStatus, MappingIn, MappingOut, NoteTypeOut, SyncOut
from app.services import anki_service

router = APIRouter(prefix="/anki", tags=["anki"], route_class=Route)


def get_anki() -> Iterator[AnkiClient]:
    client = AnkiClient()
    try:
        yield client
    finally:
        client.close()


Anki = Annotated[AnkiClient, Depends(get_anki)]
# Anki is the one on the computer where the backend runs, so its cards belong to whoever runs Monjin.
only_admins = [Depends(admin)]


@router.get("/status", dependencies=only_admins)
def status(anki: Anki) -> AnkiStatus:
    return anki_service.status(anki)


@router.get("/decks", dependencies=only_admins)
def decks(anki: Anki) -> list[str]:
    return anki.decks()


@router.get("/note-types", dependencies=only_admins)
def note_types(anki: Anki, deck: Annotated[str, Query(min_length=1)]) -> list[NoteTypeOut]:
    return anki_service.note_types(anki, deck)


@router.get("/mappings", response_model=list[MappingOut])
def mappings(db: Db, user: User) -> list[AnkiMapping]:
    return vocab_dao.mappings(db, user.id)


@router.put("/mappings", response_model=MappingOut)
def save_mapping(db: Db, user: User, data: MappingIn) -> AnkiMapping:
    return anki_service.save_mapping(db, user.id, data)


@router.delete("/mappings/{mapping_id}", status_code=204)
def delete_mapping(db: Db, user: User, mapping_id: int) -> None:
    anki_service.delete_mapping(db, user.id, mapping_id)


@router.post("/sync", response_model=SyncOut)
def sync(db: Db, user: Admin, anki: Anki) -> SyncRun:
    return anki_service.sync(db, user.id, anki)
