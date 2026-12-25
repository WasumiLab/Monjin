from datetime import datetime

from sqlalchemy import ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.core.time import utcnow
from app.models.account import Owned


class Profile(Owned, Base):
    """What the learner says about themself. Measured skill lives in Assessment."""

    __tablename__ = "profile"

    user_id: Mapped[int] = mapped_column(ForeignKey("user_account.id", ondelete="CASCADE"), primary_key=True)
    hiragana: Mapped[str] = mapped_column(String(16))
    katakana: Mapped[str] = mapped_column(String(16))
    kanji: Mapped[str] = mapped_column(String(16))
    grammar: Mapped[str] = mapped_column(String(16))
    goal: Mapped[str] = mapped_column(String(16))
    minutes_per_day: Mapped[int]
    furigana: Mapped[str] = mapped_column(String(16))
    updated_at: Mapped[datetime] = mapped_column(default=utcnow, onupdate=utcnow)


class Assessment(Owned, Base):
    """One measured result, kept as history. The newest row of a skill is its current level."""

    __tablename__ = "assessment"
    __table_args__ = (Index("ix_assessment_user_id_skill", "user_id", "skill"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    skill: Mapped[str] = mapped_column(String(32))
    correct: Mapped[int]
    total: Mapped[int]
    taken_at: Mapped[datetime] = mapped_column(default=utcnow)
