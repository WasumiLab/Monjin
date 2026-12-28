"""Lessons: which exercise comes next, with which word, and what an answer changes."""

import random
import re
from dataclasses import dataclass
from datetime import datetime
from functools import lru_cache

from sqlalchemy.orm import Session

from app.content import Choose, Content, Exercise, Order, Point, Type, Word, fill, kana, load, pieces, written
from app.core.time import utcnow
from app.daos import grammar_dao, owner, profile_dao, vocab_dao
from app.exceptions import ConflictError, MonjinError, NotFoundError
from app.models import GrammarAnswer, GrammarCard, Vocab, VocabState
from app.schemas.grammar import (
    AnswerIn,
    AnswerOut,
    ExampleOut,
    ExerciseOut,
    LessonOut,
    PieceOut,
    PointOut,
    PointRow,
    PointState,
    Text,
    WordOut,
)
from app.services import schedule

# With fewer words to choose from, a sentence could be learned by heart. Common words then fill up.
WORDS_AT_LEAST = 4
# A guess: more than a few lessons ask. A word used before that counts as not used and comes back earlier.
ANSWERS_LOOKED_AT = 200
_BEST_FIRST = [VocabState.MATURE, VocabState.YOUNG, VocabState.LEARNING]


@lru_cache
def _spellings() -> frozenset[str]:
    """Every word that `_Learner.show` can get, and every other way to write one of the word bank."""
    content = load()
    texts: list[str] = []
    for point in content.points.values():
        texts += [*point.rule, *(t for e in point.examples for t in (e.polite, e.plain) if t)]
        for e in point.exercises:
            texts += [e.solved(None), e.why, *(e.options if isinstance(e, Choose) else [])]
    in_texts = {piece.text for t in texts for piece in pieces(t) if piece.reading}
    return frozenset(in_texts.union(*(w.spellings for w in content.words.values())))


def _hiragana(text: str) -> str:
    kept = "".join(re.findall(r"[ぁ-ゖァ-ヶー]", text))
    return "".join(chr(ord(c) - 0x60) if "ァ" <= c <= "ヶ" else c for c in kept)


def _same_reading(word: Word, card: Vocab) -> bool:
    """家 is いえ or うち: only the one on the card is known. The field can hold more than the reading, such
    as a second one or the pitch, or no kana at all."""
    ours, theirs = _hiragana(kana(word.word)), _hiragana(card.reading or "")
    return not theirs or ours in theirs or theirs in ours


@dataclass
class _Learner:
    # The words of content/words.yaml that are known from Anki, the best known first.
    known: list[str]
    # Written forms that need no reading.
    readable: set[str]
    furigana: str

    def show(self, text: str) -> Text:
        def needed(piece: str) -> bool:
            return self.furigana == "all" or (self.furigana == "unknown" and piece not in self.readable)

        return [PieceOut(text=p.text, reading=p.reading if needed(p.text) else None) for p in pieces(text)]


def _learner(db: Session, user_id: int) -> _Learner:
    cards = vocab_dao.studied(db, user_id, set(_spellings()))
    by_spelling: dict[str, list[Vocab]] = {}
    for card in cards:
        by_spelling.setdefault(card.word, []).append(card)
    rank: dict[str, int] = {}
    readable = set(by_spelling)
    for word in load().words.values():
        same = [c for s in word.spellings for c in by_spelling.get(s, []) if _same_reading(word, c)]
        if same:
            rank[word.id] = min(_BEST_FIRST.index(VocabState(c.state)) for c in same)
            # Only what a card shows: someone who learned みず in kana has never seen 水.
            readable |= {p.text for p in pieces(word.word) if any(p.text in c.word for c in same)}
    known = sorted(rank, key=rank.__getitem__)
    profile = profile_dao.get(db, user_id)
    return _Learner(known, readable, profile.furigana if profile else "all")


def _key(point: Point, exercise: Exercise) -> str:
    return f"{point.id}/{exercise.id}"


def _state(point: Point, cards: dict[str, GrammarCard]) -> PointState:
    own = [cards.get(_key(point, e)) for e in point.exercises]
    if not any(own):
        return "new"
    return "done" if all(c and schedule.learned(c) for c in own) else "started"


def _point(name: str) -> Point:
    point = load().points.get(name)
    if not point:
        raise NotFoundError("There is no such grammar point.")
    return point


def points(db: Session, user_id: int) -> list[PointRow]:
    cards = grammar_dao.cards(db, user_id)
    return [
        PointRow(id=p.id, title=p.title, pattern=p.pattern, state=_state(p, cards))
        for p in load().points.values()
    ]


def point(db: Session, user_id: int, name: str) -> PointOut:
    found = _point(name)
    learner = _learner(db, user_id)
    return PointOut(
        id=found.id,
        title=found.title,
        pattern=found.pattern,
        state=_state(found, grammar_dao.cards(db, user_id)),
        rule=[learner.show(r) for r in found.rule],
        examples=[
            ExampleOut(
                polite=learner.show(e.polite),
                plain=learner.show(e.plain) if e.plain else None,
                english=e.english,
            )
            for e in found.examples
        ],
        now=utcnow(),
    )


def _next(
    point: Point, cards: dict[str, GrammarCard], now: datetime, since: datetime | None
) -> Exercise | None:
    """In Anki's order: what is due again, then something new, then what would be due in a few minutes."""
    own = [(e, cards.get(_key(point, e))) for e in point.exercises]
    in_steps = sorted(((c.due, i) for i, (_, c) in enumerate(own) if c and schedule.in_steps(c)))
    if in_steps and in_steps[0][0] <= now:
        return own[in_steps[0][1]][0]
    for exercise, card in own:
        if card is None or (since and not schedule.in_steps(card) and card.last_review < since):
            return exercise
    return own[in_steps[0][1]][0] if in_steps else None


def _last_use(answers: list[GrammarAnswer]) -> dict[str | None, int]:
    """The higher the number, the later the word was used."""
    return {a.word: i for i, a in enumerate(reversed(answers), start=1)}


def _word_for(
    content: Content,
    exercise: Exercise,
    learner: _Learner,
    here: list[GrammarAnswer],
    everywhere: list[GrammarAnswer],
) -> Word | None:
    """Of the words the learner knows, the one this exercise has not used for the longest time, or of several
    the one no exercise has. Looking only at all exercises together would give each one the same word every
    round when there are as many words as exercises. After a mistake, the same sentence comes back."""
    fitting = {w.id: w for w in content.words_for(exercise)}
    if not fitting:
        return None
    if here and not here[0].correct and here[0].word in fitting:
        return fitting[here[0].word]
    choice = [w for w in learner.known if w in fitting]
    choice += [w for w in fitting if w not in choice][: max(0, WORDS_AT_LEAST - len(choice))]
    # Words that were not used come first, in the order of `choice`.
    used_here, used = _last_use(here), _last_use(everywhere)
    return fitting[min(choice, key=lambda w: (used_here.get(w, 0), used.get(w, 0)))]


def _shuffled(options: list[str], seed: str) -> list[str]:
    """The same for the same turn, so that loading the page again doesn't move the buttons."""
    mixed = list(options)
    random.Random(seed).shuffle(mixed)
    return mixed if mixed != options else mixed[::-1]


def lesson(db: Session, user_id: int, name: str, since: datetime | None) -> LessonOut:
    point = _point(name)
    cards = grammar_dao.cards(db, user_id)
    own = [cards.get(_key(point, e)) for e in point.exercises]
    # Practising again, one right answer is enough for each.
    steps = 1 if since else len(schedule.STEPS)
    done = sum(min(steps, schedule.steps_done(c)) for c in own if c and (not since or c.last_review >= since))
    exercise = _next(point, cards, utcnow(), since)
    return LessonOut(
        exercise=_exercise_out(db, user_id, point, exercise, cards) if exercise else None,
        done=done,
        total=len(own) * steps,
    )


def _exercise_out(
    db: Session, user_id: int, point: Point, exercise: Exercise, cards: dict[str, GrammarCard]
) -> ExerciseOut:
    key = _key(point, exercise)
    learner = _learner(db, user_id)
    here = grammar_dao.newest_answers(db, user_id, ANSWERS_LOOKED_AT, key)
    everywhere = grammar_dao.newest_answers(db, user_id, ANSWERS_LOOKED_AT)
    word = _word_for(load(), exercise, learner, here, everywhere)
    turn = cards[key].answers if key in cards else 0
    options: list[str] = []
    if isinstance(exercise, Choose):
        options = _shuffled(exercise.options, f"{key} {turn}")
    elif isinstance(exercise, Order):
        options = _shuffled(exercise.parts, f"{key} {turn}")
    return ExerciseOut(
        id=exercise.id,
        kind=exercise.kind,
        style=exercise.style,
        english=word.in_english(exercise.english) if word else exercise.english,
        sentence=[] if isinstance(exercise, Order) else learner.show(fill(exercise.sentence, word)),
        options=[learner.show(fill(o, word)) for o in options],
        using=written(exercise.using) if isinstance(exercise, Type) and exercise.using else None,
        note=exercise.note if isinstance(exercise, Type) else None,
        word=WordOut(
            id=word.id, reading=kana(word.word), meaning=word.meaning, known=word.id in learner.known
        )
        if word
        else None,
        turn=turn,
    )


def answer(db: Session, user_id: int, name: str, data: AnswerIn) -> AnswerOut:
    point = _point(name)
    exercise = next((e for e in point.exercises if e.id == data.exercise), None)
    if not exercise:
        raise NotFoundError("There is no such exercise.")
    fitting = {w.id: w for w in load().words_for(exercise)}
    word = fitting.get(data.word) if data.word else None
    if bool(fitting) != bool(word):
        raise MonjinError("This exercise has changed. Load the page again.")
    key = _key(point, exercise)
    owner.lock_grammar(db, user_id)
    card = grammar_dao.cards(db, user_id).get(key)
    if data.turn != (card.answers if card else 0):
        raise ConflictError("This exercise was answered already.")
    result = exercise.grade(data.answer, word)
    now = utcnow()
    grammar_dao.save_card(db, user_id, key, schedule.after(card, result == "right", now))
    db.add(
        GrammarAnswer(
            user_id=user_id,
            exercise=key,
            word=word.id if word else None,
            answer=data.answer,
            correct=result == "right",
            answered_at=now,
        )
    )
    db.commit()
    learner = _learner(db, user_id)
    return AnswerOut(
        result=result, solution=learner.show(exercise.solved(word)), why=learner.show(exercise.why)
    )
