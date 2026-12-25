import enum
from datetime import datetime

from sqlalchemy import BigInteger, ForeignKeyConstraint, Index, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.core.time import utcnow
from app.models.account import Owned


class VocabState(enum.StrEnum):
    NEW = "new"
    LEARNING = "learning"
    YOUNG = "young"
    MATURE = "mature"


class AnkiMapping(Owned, Base):
    """Which fields of a note type hold the word, for one deck (its subdecks included)."""

    __tablename__ = "anki_mapping"
    __table_args__ = (
        UniqueConstraint("user_id", "deck", "note_type", name="uq_anki_mapping_user_id_deck_note_type"),
        # Only so that a word can refer to both columns.
        UniqueConstraint("id", "user_id", name="uq_anki_mapping_id_user_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    deck: Mapped[str]
    note_type: Mapped[str]
    word_field: Mapped[str]
    reading_field: Mapped[str | None]
    meaning_field: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(default=utcnow)


class Vocab(Owned, Base):
    """One Anki note, as of the last sync. Anki owns this data: a sync overwrites it."""

    __tablename__ = "vocab"
    __table_args__ = (
        # Both columns: the database itself refuses a word in someone else's deck.
        ForeignKeyConstraint(
            ["mapping_id", "user_id"],
            ["anki_mapping.id", "anki_mapping.user_id"],
            name="fk_vocab_mapping_id_user_id_anki_mapping",
            ondelete="CASCADE",
        ),
        UniqueConstraint("user_id", "anki_note_id", name="uq_vocab_user_id_anki_note_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    mapping_id: Mapped[int] = mapped_column(index=True)
    anki_note_id: Mapped[int] = mapped_column(BigInteger)
    word: Mapped[str]
    reading: Mapped[str | None]
    meaning: Mapped[str]
    # A plain string: PostgreSQL's own enum type would need a migration for every new state.
    state: Mapped[str] = mapped_column(String(16))
    interval_days: Mapped[int]
    reps: Mapped[int]
    lapses: Mapped[int]
    suspended: Mapped[bool]


class SyncRun(Owned, Base):
    __tablename__ = "sync_run"
    __table_args__ = (Index("ix_sync_run_user_id_id", "user_id", "id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    finished_at: Mapped[datetime] = mapped_column(default=utcnow)
    added: Mapped[int]
    updated: Mapped[int]
    removed: Mapped[int]
    skipped: Mapped[int]
    total: Mapped[int]
