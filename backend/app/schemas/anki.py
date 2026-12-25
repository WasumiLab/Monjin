from datetime import datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field

from app.models import VocabState

# PostgreSQL refuses a NUL character, and a name too long for an index.
AnkiName = Annotated[str, AfterValidator(lambda v: v.replace("\0", "")), Field(min_length=1, max_length=300)]


class AnkiStatus(BaseModel):
    connected: bool
    url: str
    error: str | None = None


class NoteTypeOut(BaseModel):
    name: str
    cards: int
    fields: list[str]
    sample: dict[str, str]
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


class SyncOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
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
