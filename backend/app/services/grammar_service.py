"""Lessons: which exercise comes next, with which word, and what an answer changes."""

import random
import re
from dataclasses import dataclass
from datetime import datetime
from functools import lru_cache

from sqlalchemy.orm import Session

from app.content import (
    Choose,
    Content,
    Exercise,
    Order,
    Part,
    Point,
    Scene,
    Scenes,
    Type,
    Word,
    fill,
    kana,
    load,
    pieces,
)
from app.core.time import utcnow
from app.daos import grammar_dao, owner, profile_dao, vocab_dao
from app.exceptions import ConflictError, MonjinError, NotFoundError
from app.models import GrammarAnswer, GrammarCard, GrammarMark, Vocab, VocabState
from app.schemas.grammar import (
    AnswerIn,
    AnswerOut,
    BlockOut,
    ExampleOut,
    ExerciseOut,
    GroupOut,
    LessonOut,
    LessonResetIn,
    LineOut,
    PartOut,
    PieceOut,
    PointOut,
    PointRow,
    SceneOut,
    ScenesOut,
    SentenceOut,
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
def _words_in_texts() -> dict[str, set[str]]:
    """Every word with a reading that `_Learner.show` can get outside the word bank, with its readings."""
    content = load()
    texts: list[str] = []
    for point in content.points.values():
        texts += [point.pattern, *point.rule, *(t for e in point.examples for t in (e.polite, e.plain) if t)]
        for scene in (*point.scenes.polite, *point.scenes.plain) if point.scenes else ():
            texts += [scene.says.text] if scene.says else []
            texts += [s.caption for s in scene.sentences if s.caption]
            texts += [t for b in scene.blocks for t in (b.text, b.note) if t]
        if point.scenes and point.scenes.tip:
            texts.append(point.scenes.tip)
        for e in point.exercises:
            texts += [e.solved(None), e.why, *(e.options if isinstance(e, Choose) else [])]
    found: dict[str, set[str]] = {}
    for piece in (piece for text in texts for piece in pieces(text)):
        if piece.reading:
            found.setdefault(piece.text, set()).add(piece.reading)
    return found


@lru_cache
def _spellings() -> frozenset[str]:
    """Every word that `_Learner.show` can get, and every other way to write one of the word bank."""
    return frozenset(_words_in_texts()).union(*(w.spellings for w in load().words.values()))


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
            if self.furigana != "unknown":
                return self.furigana == "all"
            # A card for 何 teaches なに or なん. Which one fits here, it doesn't say.
            return piece not in self.readable or len(_words_in_texts().get(piece, ())) > 1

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


@dataclass
class _Progress:
    """What one learner has done, in all points."""

    cards: dict[str, GrammarCard]
    marks: dict[str, GrammarMark]

    def learned(self, point: Point, part: Part) -> set[str]:
        cards = {e.id: self.cards.get(_key(point, e)) for e in point.exercises_of(part)}
        return {name for name, card in cards.items() if card and schedule.learned(card)}

    def finished(self, point: Point, part: Part) -> bool:
        return len(self.learned(point, part)) == len(point.exercises_of(part))

    def earned(self, point: Point, part: Part) -> bool:
        return f"{point.id}/{part}" in self.marks or self.finished(point, part)

    def is_open(self, point: Point, part: Part) -> bool:
        return part != "mix" or all(self.earned(point, p) for p in point.parts if p != "mix")

    def growth(self, point: Point, part: Part) -> int:
        """The mark grows with every kind of exercise. Its last piece, the petals, needs all of them."""
        if self.earned(point, part):
            return 3
        learned, kinds = self.learned(point, part), dict[str, set[str]]()
        for e in point.exercises_of(part):
            kinds.setdefault(e.kind, set()).add(e.id)
        return sum(ids <= learned for ids in kinds.values())

    def moss(self, point: Point, part: Part) -> int:
        """Moss over an earned mark. It draws back as the exercises that were added later get done."""
        mark = self.marks.get(f"{point.id}/{part}")
        if not mark or self.finished(point, part):
            return 0
        return 1 if self.learned(point, part) - set(mark.exercises) else 2

    def show(self, point: Point, part: Part) -> PartOut:
        own = point.exercises_of(part)
        return PartOut(
            part=part,
            open=self.is_open(point, part),
            started=any(_key(point, e) in self.cards for e in own),
            done=len(self.learned(point, part)),
            total=len(own),
            growth=self.growth(point, part),
            moss=self.moss(point, part),
        )


def _progress(db: Session, user_id: int) -> _Progress:
    return _Progress(grammar_dao.cards(db, user_id), grammar_dao.marks(db, user_id))


def _point(name: str) -> Point:
    point = load().points.get(name)
    if not point:
        raise NotFoundError("There is no such grammar point.")
    return point


def points(db: Session, user_id: int) -> list[PointRow]:
    learner, progress = _learner(db, user_id), _progress(db, user_id)
    return [_row(p, learner, progress) for p in load().points.values()]


def _row(point: Point, learner: _Learner, progress: _Progress) -> PointRow:
    return PointRow(
        id=point.id,
        title=point.title,
        pattern=learner.show(point.pattern),
        parts=[progress.show(point, p) for p in point.parts],
    )


def _scene(scene: Scene, learner: _Learner) -> SceneOut:
    def shown(text: str | None) -> Text | None:
        return learner.show(text) if text else None

    said = scene.says
    return SceneOut(
        title=scene.title,
        picture=scene.picture,
        says=LineOut(who=said.who, text=learner.show(said.text), english=said.english) if said else None,
        sentences=[
            SentenceOut(
                caption=shown(s.caption),
                groups=[
                    GroupOut(
                        label=g.label,
                        blocks=[
                            BlockOut(
                                text=learner.show(b.text), gloss=b.gloss, role=b.role, note=shown(b.note)
                            )
                            for b in g.blocks
                        ],
                    )
                    for g in s.groups
                ],
            )
            for s in scene.sentences
        ],
    )


def _scenes(scenes: Scenes, learner: _Learner) -> ScenesOut:
    return ScenesOut(
        polite=[_scene(s, learner) for s in scenes.polite],
        plain=[_scene(s, learner) for s in scenes.plain],
        tip=learner.show(scenes.tip) if scenes.tip else None,
    )


def point(db: Session, user_id: int, name: str) -> PointOut:
    found = _point(name)
    learner = _learner(db, user_id)
    return PointOut(
        **dict(_row(found, learner, _progress(db, user_id))),
        scenes=_scenes(found.scenes, learner) if found.scenes else None,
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
    point: Point, part: Part, cards: dict[str, GrammarCard], now: datetime, since: datetime | None
) -> Exercise | None:
    """In Anki's order: what is due again, then something new, then what would be due in a few minutes."""
    own = [(e, cards.get(_key(point, e))) for e in point.exercises_of(part)]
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
    turn: int,
) -> Word | None:
    """Of the words the learner knows, the one this exercise has not used for the longest time, or of several
    the one no exercise has. Looking only at all exercises together would give each one the same word every
    round when there are as many words as exercises. After a mistake, the same sentence comes back,
    unless the exercise was reset since."""
    fitting = {w.id: w for w in content.words_for(exercise)}
    if not fitting:
        return None
    if turn and here and not here[0].correct and here[0].word in fitting:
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


def _stop_if_closed(point: Point, part: Part, progress: _Progress) -> None:
    if not progress.is_open(point, part):
        raise MonjinError("The mix opens when you have finished polite and plain.")


def lesson(db: Session, user_id: int, name: str, part: Part, since: datetime | None) -> LessonOut:
    point = _point(name)
    if part not in point.parts:
        raise NotFoundError("This lesson has no such part.")
    progress = _progress(db, user_id)
    _stop_if_closed(point, part, progress)
    cards = progress.cards
    own = [cards.get(_key(point, e)) for e in point.exercises_of(part)]
    # Practising again, one right answer is enough for each.
    steps = 1 if since else len(schedule.STEPS)
    done = sum(min(steps, schedule.steps_done(c)) for c in own if c and (not since or c.last_review >= since))
    exercise = _next(point, part, cards, utcnow(), since)
    return LessonOut(
        exercise=_exercise_out(db, user_id, point, exercise, cards) if exercise else None,
        part=progress.show(point, part),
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
    turn = cards[key].answers if key in cards else 0
    word = _word_for(load(), exercise, learner, here, everywhere, turn)
    options: list[str] = []
    if isinstance(exercise, Choose):
        options = _shuffled(exercise.options, f"{key} {turn}")
    elif isinstance(exercise, Order):
        options = _shuffled(exercise.parts, f"{key} {turn}")
    return ExerciseOut(
        id=exercise.id,
        kind=exercise.kind,
        style=exercise.style,
        tone=exercise.tone,
        english=word.in_english(exercise.english) if word else exercise.english,
        sentence=[] if isinstance(exercise, Order) else learner.show(fill(exercise.sentence, word)),
        options=[learner.show(fill(o, word)) for o in options],
        using=learner.show(fill(exercise.using, word))
        if isinstance(exercise, Type) and exercise.using
        else None,
        note=exercise.note if isinstance(exercise, Type) else None,
        word=WordOut(
            id=word.id, reading=kana(word.word), meaning=word.meaning, known=word.id in learner.known
        )
        if word
        else None,
        turn=turn,
    )


def _keep_mark(db: Session, user_id: int, point: Point, part: Part) -> None:
    """Saved, not only worked out from the cards: it has to outlast exercises that are added later."""
    progress, key = _progress(db, user_id), f"{point.id}/{part}"
    if not progress.finished(point, part):
        return
    ids, mark = [e.id for e in point.exercises_of(part)], progress.marks.get(key)
    if not mark or mark.exercises != ids:
        grammar_dao.save_mark(db, user_id, key, ids)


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
    progress = _progress(db, user_id)
    _stop_if_closed(point, exercise.part, progress)
    card = progress.cards.get(key)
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
    _keep_mark(db, user_id, point, exercise.part)
    db.commit()
    learner = _learner(db, user_id)
    return AnswerOut(
        result=result,
        solution=learner.show(exercise.solved(word)),
        why=learner.show(exercise.why),
    )


def reset(db: Session, user_id: int, name: str, data: LessonResetIn) -> None:
    """Everything in these points is new again. The points come in the order they are taught."""
    names = list(load().points)
    first = names.index(_point(name).id)
    chosen = {"only": [name], "onward": names[first:], "all": names}[data.scope]
    # An answer that is being saved would otherwise bring its card back.
    owner.lock_grammar(db, user_id)
    grammar_dao.forget(db, user_id, chosen)
    db.commit()
