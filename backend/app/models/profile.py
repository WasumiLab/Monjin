from datetime import datetime

from sqlalchemy import CheckConstraint, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.core.time import utcnow


class Profile(Base):
    """What the learner says about themself. One row. Measured skill lives in Assessment."""

    __tablename__ = "profile"
    __table_args__ = (CheckConstraint("id = 1", name="single_row"),)

    id: Mapped[int] = mapped_column(primary_key=True, default=1)
    hiragana: Mapped[str] = mapped_column(String(16))
    katakana: Mapped[str] = mapped_column(String(16))
    kanji: Mapped[str] = mapped_column(String(16))
    grammar: Mapped[str] = mapped_column(String(16))
    goal: Mapped[str] = mapped_column(String(16))
    minutes_per_day: Mapped[int]
    furigana: Mapped[str] = mapped_column(String(16))
    updated_at: Mapped[datetime] = mapped_column(default=utcnow, onupdate=utcnow)


class Assessment(Base):
    """One measured result, kept as history. The newest row of a skill is its current level."""

    __tablename__ = "assessment"

    id: Mapped[int] = mapped_column(primary_key=True)
    skill: Mapped[str] = mapped_column(String(32), index=True)
    correct: Mapped[int]
    total: Mapped[int]
    taken_at: Mapped[datetime] = mapped_column(default=utcnow)
