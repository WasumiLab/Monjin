from datetime import datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, Field

from app.content import Style
from app.models.grammar import ANSWER_MAX

PointState = Literal["new", "started", "done"]


class PieceOut(BaseModel):
    """A part of a Japanese text. The reading is empty where the learner doesn't want or need one."""

    text: str
    reading: str | None


Text = list[PieceOut]


class PointRow(BaseModel):
    id: str
    title: str
    pattern: str
    state: PointState


class ExampleOut(BaseModel):
    polite: Text
    plain: Text | None
    english: str


class PointOut(PointRow):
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
    english: str
    # With ＿ for the gap. Empty when the learner puts the whole sentence in order.
    sentence: Text
    # What to choose from, or the parts to put in order.
    options: list[Text]
    using: str | None
    note: str | None
    word: WordOut | None
    turn: int


class LessonOut(BaseModel):
    """The next exercise, none at the end, and how far the lesson is, in right answers."""

    exercise: ExerciseOut | None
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


class AnswerOut(BaseModel):
    result: Literal["right", "other_style", "wrong"]
    solution: Text
    why: Text
