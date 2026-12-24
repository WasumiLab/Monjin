from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.daos import vocab_dao
from app.models import VocabState
from app.schemas.anki import SyncOut, VocabOut, VocabPage, VocabStats

router = APIRouter(prefix="/vocab", tags=["vocab"])
Db = Annotated[Session, Depends(get_db)]


@router.get("")
def vocab(
    db: Db,
    state: VocabState | None = None,
    q: str | None = None,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> VocabPage:
    # PostgreSQL refuses a text with a NUL character.
    q = q.replace("\0", "").strip() if q else None
    items, total = vocab_dao.page(db, state, q, offset, limit)
    return VocabPage(items=[VocabOut.model_validate(v) for v in items], total=total)


@router.get("/stats")
def stats(db: Db) -> VocabStats:
    counts = vocab_dao.counts(db)
    last = vocab_dao.last_sync(db)
    return VocabStats(
        counts=counts, total=sum(counts.values()), last_sync=SyncOut.model_validate(last) if last else None
    )
