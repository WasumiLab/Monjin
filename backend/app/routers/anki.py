import asyncio
from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import APIRouter, Depends, Request
from pydantic import TypeAdapter, ValidationError

from app.daos import vocab_dao
from app.exceptions import AnkiError, BusyError, ConflictError, TooLargeError
from app.models import AnkiMapping, SyncRun
from app.routers.access import Db, Route, User
from app.schemas.anki import (
    NOTE_TYPES_MAX_BYTES,
    SYNC_MAX_BYTES,
    MappingIn,
    MappingOut,
    NoteTypeOut,
    NoteTypesIn,
    SyncIn,
    SyncOut,
)
from app.services import anki_service

router = APIRouter(prefix="/anki", tags=["anki"], route_class=Route)

# A slow connection needs minutes for the largest upload. One that has gone away would never end.
UPLOAD_SECONDS = 600
WAIT_SECONDS = 60
_SYNC_IN = TypeAdapter(SyncIn)


@router.get("/mappings", response_model=list[MappingOut])
def mappings(db: Db, user: User) -> list[AnkiMapping]:
    return vocab_dao.mappings(db, user.id)


@router.put("/mappings", response_model=MappingOut)
def save_mapping(db: Db, user: User, data: MappingIn) -> AnkiMapping:
    return anki_service.save_mapping(db, user.id, data)


@router.delete("/mappings/{mapping_id}", status_code=204)
def delete_mapping(db: Db, user: User, mapping_id: int) -> None:
    anki_service.delete_mapping(db, user.id, mapping_id)


async def _read(request: Request, limit: int) -> bytes:
    """The body, for endpoints that take a lot. FastAPI would read any size, before it asks for a login, and
    check it on the one thread that serves everybody."""
    too_large = TooLargeError(
        "Your decks are too large for one sync. Choose a shorter field for the meaning, or remove a deck. "
        "Nothing was changed."
    )
    announced = request.headers.get("content-length", "")
    if announced.isdecimal() and int(announced) > limit:
        raise too_large
    body = bytearray()
    try:
        async with asyncio.timeout(UPLOAD_SECONDS):
            async for part in request.stream():
                body += part
                if len(body) > limit:
                    raise too_large
    except TimeoutError as e:
        raise BusyError("Sending your words took too long. Nothing was changed. Try again.") from e
    return bytes(body)


def _parse[T](model: TypeAdapter[T], body: bytes) -> T:
    try:
        return model.validate_json(body)
    except ValidationError as e:
        place = ".".join(str(part) for part in e.errors(include_input=False)[0]["loc"])
        raise AnkiError(
            f"Monjin can't read what this page sent ({place or 'no JSON'}). Nothing was changed. "
            "Load the page again and try once more."
        ) from None


async def note_types_body(request: Request, _: User) -> bytes:
    return await _read(request, NOTE_TYPES_MAX_BYTES)


@router.post("/note-types")
def note_types(body: Annotated[bytes, Depends(note_types_body)]) -> list[NoteTypeOut]:
    return anki_service.describe(_parse(NoteTypesIn, body))


# A sync can need a lot of memory and keeps Python busy, which slows down every other page. So there is one
# per account, from the upload on, and one at a time gets past the upload. Both count for this server process
# only: a lock in the database would hold a connection during the upload.
_syncing: set[int] = set()
_turns = asyncio.Semaphore(1)


async def sync_body(request: Request, user: User) -> AsyncIterator[bytes]:
    user_id = user.id
    if user_id in _syncing:
        raise ConflictError("A sync is running. Try again when it is done.")
    _syncing.add(user_id)
    try:
        body = await _read(request, SYNC_MAX_BYTES)
        try:
            async with asyncio.timeout(WAIT_SECONDS):
                await _turns.acquire()
        except TimeoutError as e:
            raise BusyError("Too many people are syncing right now. Try again in a moment.") from e
        try:
            yield body
        finally:
            _turns.release()
    finally:
        _syncing.discard(user_id)


@router.post("/sync", response_model=SyncOut)
def sync(db: Db, user: User, body: Annotated[bytes, Depends(sync_body)]) -> SyncRun:
    return anki_service.sync(db, user.id, _parse(_SYNC_IN, body))
