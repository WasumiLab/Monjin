"""When an exercise comes back: the FSRS scheduler that Anki offers, with Anki's own short steps for something
new or forgotten."""

from datetime import datetime, timedelta
from typing import Any

from fsrs import Card, Rating, Scheduler, State

from app.models import GrammarCard

# After the last step, a card leaves the lesson and is due on another day.
STEPS = (timedelta(minutes=1), timedelta(minutes=10))
_scheduler = Scheduler(learning_steps=STEPS, relearning_steps=STEPS[1:])


def in_steps(card: GrammarCard) -> bool:
    """Still in the short steps, so it belongs to the lesson that is going on."""
    return card.state != State.Review


def steps_done(card: GrammarCard) -> int:
    """Of STEPS, for the progress of a lesson. A mistake starts them again."""
    return (card.step or 0) if in_steps(card) else len(STEPS)


def learned(card: GrammarCard) -> bool:
    """It has left the steps at least once. One that was forgotten later still counts."""
    return card.state != State.Learning


def after(card: GrammarCard | None, correct: bool, now: datetime) -> dict[str, Any]:
    """The columns of the card after an answer. Monjin knows whether it was right, so Anki's other two
    buttons, Hard and Easy, are never needed."""
    before = Card(card_id=0, due=now)
    if card:
        before = Card(
            card_id=0,
            state=State(card.state),
            step=card.step,
            stability=card.stability,
            difficulty=card.difficulty,
            due=card.due,
            last_review=card.last_review,
        )
    result, _ = _scheduler.review_card(before, Rating.Good if correct else Rating.Again, now)
    return {
        "state": int(result.state),
        "step": result.step,
        "stability": result.stability,
        "difficulty": result.difficulty,
        "due": result.due,
        "last_review": now,
        "answers": (card.answers if card else 0) + 1,
    }
