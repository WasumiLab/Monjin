from typing import Annotated

from fastapi import APIRouter, Query

from app.daos import vocab_dao
from app.models import VocabState
from app.routers.access import Db, Route, User
from app.schemas.anki import SyncOut, VocabOut, VocabPage, VocabStats

router = APIRouter(prefix="/vocab", tags=["vocab"], route_class=Route)


@router.get("")
def vocab(
    db: Db,
    user: User,
    state: VocabState | None = None,
    q: str | None = None,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> VocabPage:
    # PostgreSQL refuses a text with a NUL character.
    q = q.replace("\0", "").strip() if q else None
    items, total = vocab_dao.page(db, user.id, state, q, offset, limit)
    return VocabPage(items=[VocabOut.model_validate(v) for v in items], total=total)


@router.get("/stats")
def stats(db: Db, user: User) -> VocabStats:
    counts = vocab_dao.counts(db, user.id)
    last = vocab_dao.last_sync(db, user.id)
    return VocabStats(
        counts=counts, total=sum(counts.values()), last_sync=SyncOut.model_validate(last) if last else None
    )
