from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models import VocabState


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
    deck: str = Field(min_length=1)
    note_type: str = Field(min_length=1)
    word_field: str = Field(min_length=1)
    reading_field: str | None = None
    meaning_field: str = Field(min_length=1)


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
