from sqlalchemy import ColumnElement, func, or_, select
from sqlalchemy.orm import Session

from app.models import AnkiMapping, SyncRun, Vocab, VocabState


def by_note_id(db: Session) -> dict[int, Vocab]:
    return {v.anki_note_id: v for v in db.scalars(select(Vocab))}


def page(
    db: Session, state: VocabState | None, q: str | None, offset: int, limit: int
) -> tuple[list[Vocab], int]:
    where: list[ColumnElement[bool]] = []
    if state:
        where.append(Vocab.state == state)
    if q:
        where.append(
            or_(*(col.icontains(q, autoescape=True) for col in (Vocab.word, Vocab.reading, Vocab.meaning)))
        )
    total = db.scalar(select(func.count()).select_from(Vocab).where(*where)) or 0
    # The id breaks ties, or a row could show up on two pages.
    order = (Vocab.interval_days.desc(), Vocab.word, Vocab.id)
    items = db.scalars(select(Vocab).where(*where).order_by(*order).offset(offset).limit(limit))
    return list(items), total


def counts(db: Session) -> dict[VocabState, int]:
    rows = db.execute(select(Vocab.state, func.count()).group_by(Vocab.state))
    found = {state: n for state, n in rows}
    return {s: found.get(s.value, 0) for s in VocabState}


def last_sync(db: Session) -> SyncRun | None:
    return db.scalars(select(SyncRun).order_by(SyncRun.id.desc()).limit(1)).first()


def mappings(db: Session) -> list[AnkiMapping]:
    return list(db.scalars(select(AnkiMapping).order_by(AnkiMapping.id)))


def mapping(db: Session, mapping_id: int) -> AnkiMapping | None:
    return db.get(AnkiMapping, mapping_id)


def mapping_for(db: Session, deck: str, note_type: str) -> AnkiMapping | None:
    return db.scalars(select(AnkiMapping).filter_by(deck=deck, note_type=note_type)).first()
