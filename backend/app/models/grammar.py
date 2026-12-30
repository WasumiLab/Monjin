from datetime import datetime

from sqlalchemy import ARRAY, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.core.time import utcnow
from app.models.account import Owned

# "<point>/<exercise>", as in content/. Changing a name there starts the exercise anew for everyone.
EXERCISE_MAX = 64
WORD_MAX = 40
ANSWER_MAX = 100


class GrammarCard(Owned, Base):
    """When an exercise comes back, in the terms of FSRS (services/schedule.py). Without a row, it is new."""

    __tablename__ = "grammar_card"

    user_id: Mapped[int] = mapped_column(ForeignKey("user_account.id", ondelete="CASCADE"), primary_key=True)
    exercise: Mapped[str] = mapped_column(String(EXERCISE_MAX), primary_key=True)
    state: Mapped[int]
    step: Mapped[int | None]
    stability: Mapped[float]
    difficulty: Mapped[float]
    due: Mapped[datetime]
    last_review: Mapped[datetime]
    # How often it was answered. The page sends it back, so that one answer never counts twice.
    answers: Mapped[int]


class GrammarMark(Owned, Base):
    """The hanamaru for a finished part of a point."""

    __tablename__ = "grammar_mark"

    user_id: Mapped[int] = mapped_column(ForeignKey("user_account.id", ondelete="CASCADE"), primary_key=True)
    # "<point>/<part>", with a part as in app/content.py.
    part: Mapped[str] = mapped_column(String(EXERCISE_MAX), primary_key=True)
    # What was finished for it. Exercises of the part that are missing here came later.
    exercises: Mapped[list[str]] = mapped_column(ARRAY(String(EXERCISE_MAX)))
    earned_at: Mapped[datetime] = mapped_column(default=utcnow)


class GrammarAnswer(Owned, Base):
    """Every answer, kept as history. The cards can be computed anew from it: as many of the newest answers as
    `GrammarCard.answers` says belong to the card, and older ones came before a reset."""

    __tablename__ = "grammar_answer"
    __table_args__ = (Index("ix_grammar_answer_user_id_id", "user_id", "id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    exercise: Mapped[str] = mapped_column(String(EXERCISE_MAX))
    # The word that stood in the sentence, as in content/words.yaml. Empty without one.
    word: Mapped[str | None] = mapped_column(String(WORD_MAX))
    answer: Mapped[str] = mapped_column(String(ANSWER_MAX))
    correct: Mapped[bool]
    answered_at: Mapped[datetime] = mapped_column(default=utcnow)
