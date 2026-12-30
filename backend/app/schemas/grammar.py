from datetime import datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, Field

from app.content import Part, Style, Tone
from app.models.grammar import ANSWER_MAX


class PieceOut(BaseModel):
    """A part of a Japanese text. The reading is empty where the learner doesn't want or need one."""

    text: str
    reading: str | None


Text = list[PieceOut]


class PartOut(BaseModel):
    """How far a part of a point is, and its mark."""

    part: Part
    # The mix opens after the others.
    open: bool
    started: bool
    # In exercises.
    done: int
    total: int
    # The hanamaru, from 0 for nothing to 3 for all of it.
    growth: int
    # How much of an earned one is overgrown, because the part got new exercises: 0 nothing, 1 some, 2 a lot.
    moss: int


class PointRow(BaseModel):
    id: str
    title: str
    pattern: Text
    parts: list[PartOut]


class ExampleOut(BaseModel):
    polite: Text
    plain: Text | None
    english: str


class LineOut(BaseModel):
    who: Literal["you", "staff", "friend"]
    text: Text
    english: str


class BlockOut(BaseModel):
    text: Text
    gloss: str
    role: Literal["topic", "particle", "noun", "verb", "voice", "dropped"]
    note: Text | None


class GroupOut(BaseModel):
    label: str | None
    blocks: list[BlockOut]


class SentenceOut(BaseModel):
    caption: Text | None
    groups: list[GroupOut]


class SceneOut(BaseModel):
    title: str
    picture: str | None
    says: LineOut | None
    sentences: list[SentenceOut]


class ScenesOut(BaseModel):
    polite: list[SceneOut]
    plain: list[SceneOut]
    tip: Text | None


class PointOut(PointRow):
    scenes: ScenesOut | None
    rule: list[Text]
    examples: list[ExampleOut]
    # For `since` of a lesson. The clock of the learner's device can be wrong.
    now: datetime


class WordOut(BaseModel):
    """The word that changes. `known`: the learner has begun to learn it in Anki."""

    id: str
    reading: str
    meaning: str
    known: bool


class ExerciseOut(BaseModel):
    id: str
    kind: Literal["choose", "order", "type"]
    style: Style
    tone: Tone | None
    english: str
    # With ＿ for the gap. Empty when the learner puts the whole sentence in order.
    sentence: Text
    # What to choose from, or the parts to put in order.
    options: list[Text]
    using: Text | None
    note: str | None
    word: WordOut | None
    turn: int


class LessonOut(BaseModel):
    """The next exercise, none at the end, and how far the lesson is, in right answers."""

    exercise: ExerciseOut | None
    part: PartOut
    done: int
    total: int


class AnswerIn(BaseModel):
    exercise: str
    word: str | None
    # PostgreSQL refuses a text with a NUL character.
    answer: Annotated[
        str, Field(min_length=1, max_length=ANSWER_MAX), AfterValidator(lambda v: v.replace("\0", ""))
    ]
    turn: int


class LessonResetIn(BaseModel):
    """What to learn anew: only this point, this one and all that come after it, or every point."""

    scope: Literal["only", "onward", "all"]


class AnswerOut(BaseModel):
    result: Literal["right", "other_style", "wrong"]
    solution: Text
    why: Text
