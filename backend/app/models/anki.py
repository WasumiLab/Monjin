import enum
from datetime import datetime

from sqlalchemy import BigInteger, ForeignKey, Index, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.core.time import utcnow


class VocabState(enum.StrEnum):
    NEW = "new"
    LEARNING = "learning"
    YOUNG = "young"
    MATURE = "mature"


class AnkiMapping(Base):
    """Which fields of a note type hold the word, for one deck (its subdecks included)."""

    __tablename__ = "anki_mapping"
    __table_args__ = (UniqueConstraint("deck", "note_type", name="uq_anki_mapping_deck_note_type"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    deck: Mapped[str]
    note_type: Mapped[str]
    word_field: Mapped[str]
    reading_field: Mapped[str | None]
    meaning_field: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(default=utcnow)


class Vocab(Base):
    """One Anki note, as of the last sync. Anki owns this data: a sync overwrites it."""

    __tablename__ = "vocab"
    __table_args__ = (Index("ix_vocab_state_word", "state", "word"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    mapping_id: Mapped[int] = mapped_column(ForeignKey("anki_mapping.id", ondelete="CASCADE"), index=True)
    anki_note_id: Mapped[int] = mapped_column(BigInteger, unique=True)
    word: Mapped[str]
    reading: Mapped[str | None]
    meaning: Mapped[str]
    # A plain string: a CHECK constraint would need a table rebuild for every new state.
    state: Mapped[str] = mapped_column(String(16))
    interval_days: Mapped[int]
    reps: Mapped[int]
    lapses: Mapped[int]
    suspended: Mapped[bool]


class SyncRun(Base):
    __tablename__ = "sync_run"

    id: Mapped[int] = mapped_column(primary_key=True)
    finished_at: Mapped[datetime] = mapped_column(default=utcnow)
    added: Mapped[int]
    updated: Mapped[int]
    removed: Mapped[int]
    skipped: Mapped[int]
    total: Mapped[int]
