from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Script = Literal["hiragana", "katakana"]
KanaLevel = Literal["none", "some", "most", "all"]


class ProfileIn(BaseModel):
    hiragana: KanaLevel
    katakana: KanaLevel
    kanji: Literal["none", "some", "hundreds", "many"]
    grammar: Literal["none", "basics", "n5", "n4"]
    goal: Literal["talk", "travel", "read", "media", "exam"]
    minutes_per_day: int = Field(ge=5, le=240)
    furigana: Literal["all", "unknown", "off"]


class AssessmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    skill: str
    correct: int
    total: int
    taken_at: datetime


class ProfileFields(ProfileIn):
    model_config = ConfigDict(from_attributes=True)
    updated_at: datetime


class ProfileOut(BaseModel):
    """`stated` is the self-rating (null before the questionnaire), `measured` the newest result per skill."""

    stated: ProfileFields | None
    measured: list[AssessmentOut]


class KanaAnswer(BaseModel):
    char: str = Field(min_length=1, max_length=1)
    answer: str = Field(max_length=10)


class KanaCheckIn(BaseModel):
    answers: list[KanaAnswer] = Field(min_length=1, max_length=20)


class KanaResult(BaseModel):
    char: str
    correct: bool
    expected: str


class KanaCheckOut(BaseModel):
    results: list[KanaResult]
