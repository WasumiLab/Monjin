from datetime import datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, FailFast, Field, TypeAdapter
from pydantic.dataclasses import dataclass

from app.models import VocabState

# PostgreSQL refuses a NUL character, and a name too long for an index.
AnkiName = Annotated[str, AfterValidator(lambda v: v.replace("\0", "")), Field(min_length=1, max_length=300)]


# Any account can send these, so every part has a limit, and a list or a dict ends at its first mistake:
# pydantic would otherwise describe each one, which takes far more memory than the request itself. The page
# shortens a longer field before it sends it.
SYNC_MAX_BYTES = 40_000_000
NOTE_TYPES_MAX_BYTES = 5_000_000
NOTES_MAX = 100_000
FIELD_MAX = 3_000
FIELDS_MAX = 500
# What fits into the database, also after adding up the cards of a note.
CARDS_MAX = 2_000
Count = Annotated[int, Field(ge=0, le=1_000_000)]
Int32 = Annotated[int, Field(ge=-(2**31), le=2**31 - 1)]
Fields = Annotated[
    dict[str, Annotated[str, Field(max_length=FIELD_MAX)]], FailFast(), Field(max_length=FIELDS_MAX)
]


class NoteTypeIn(BaseModel):
    """A note type in a deck, with the fields of one card as they are in Anki."""

    name: str
    cards: int
    fields: Annotated[list[str], FailFast(), Field(max_length=FIELDS_MAX)]
    sample: Fields


NoteTypesIn = TypeAdapter(Annotated[list[NoteTypeIn], FailFast()])


class NoteTypeOut(NoteTypeIn):
    guess_word: str | None
    guess_reading: str | None
    guess_meaning: str | None


class MappingIn(BaseModel):
    deck: AnkiName
    note_type: AnkiName
    word_field: AnkiName
    reading_field: AnkiName | None = None
    meaning_field: AnkiName


class MappingOut(MappingIn):
    model_config = ConfigDict(from_attributes=True)
    id: int


# Dataclasses with slots, because a sync has very many of them: a model takes several times the memory.
@dataclass(slots=True)
class CardIn:
    """What AnkiConnect says about a card, under its names."""

    type: int
    queue: int
    interval: Int32
    reps: Count
    lapses: Count


@dataclass(slots=True)
class NoteIn:
    id: Annotated[int, Field(ge=0, le=2**63 - 1)]
    fields: Fields
    cards: Annotated[list[CardIn], FailFast(), Field(min_length=1, max_length=CARDS_MAX)]


class DeckIn(MappingOut):
    """A deck as it was set up when the page read it, and its notes."""

    notes: Annotated[list[NoteIn], FailFast()]


class SyncIn(BaseModel):
    # The newest sync before the page began to read.
    last_sync: int | None
    decks: Annotated[list[DeckIn], FailFast()]


class SyncOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    finished_at: datetime
    added: int
    updated: int
    removed: int
    skipped: int
    total: int


class VocabOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    word: str
    reading: str | None
    meaning: str
    state: VocabState
    interval_days: int
    lapses: int
    suspended: bool


class VocabPage(BaseModel):
    items: list[VocabOut]
    total: int


class VocabStats(BaseModel):
    counts: dict[VocabState, int]
    total: int
    last_sync: SyncOut | None
