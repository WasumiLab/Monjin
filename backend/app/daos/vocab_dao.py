from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.daos import owner
from app.models import AnkiMapping, SyncRun, Vocab, VocabState


def by_note_id(db: Session, user_id: int) -> dict[int, Vocab]:
    return {v.anki_note_id: v for v in db.scalars(select(Vocab).where(owner.owned_by(Vocab, user_id)))}


def page(
    db: Session, user_id: int, state: VocabState | None, q: str | None, offset: int, limit: int
) -> tuple[list[Vocab], int]:
    where = [owner.owned_by(Vocab, user_id)]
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


def studied(db: Session, user_id: int, spellings: set[str]) -> list[Vocab]:
    """Which of these words the learner has begun to learn in Anki."""
    return list(
        db.scalars(
            select(Vocab).where(
                owner.owned_by(Vocab, user_id), Vocab.word.in_(spellings), Vocab.state != VocabState.NEW
            )
        )
    )


def counts(db: Session, user_id: int) -> dict[VocabState, int]:
    rows = db.execute(
        select(Vocab.state, func.count()).where(owner.owned_by(Vocab, user_id)).group_by(Vocab.state)
    )
    found = {state: n for state, n in rows}
    return {s: found.get(s.value, 0) for s in VocabState}


def last_sync(db: Session, user_id: int) -> SyncRun | None:
    return db.scalars(
        select(SyncRun).where(owner.owned_by(SyncRun, user_id)).order_by(SyncRun.id.desc()).limit(1)
    ).first()


def mappings(db: Session, user_id: int) -> list[AnkiMapping]:
    return list(
        db.scalars(select(AnkiMapping).where(owner.owned_by(AnkiMapping, user_id)).order_by(AnkiMapping.id))
    )


def mapping(db: Session, user_id: int, mapping_id: int) -> AnkiMapping | None:
    return db.scalars(
        select(AnkiMapping).where(owner.owned_by(AnkiMapping, user_id), AnkiMapping.id == mapping_id)
    ).first()


def mapping_for(db: Session, user_id: int, deck: str, note_type: str) -> AnkiMapping | None:
    return db.scalars(
        select(AnkiMapping).where(
            owner.owned_by(AnkiMapping, user_id),
            AnkiMapping.deck == deck,
            AnkiMapping.note_type == note_type,
        )
    ).first()
