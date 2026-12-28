"""The teaching material in content/: read once, and checked as far as a program can.

order.yaml names the grammar points, grammar/<point>.yaml holds one of them, words.yaml the words
that change in the sentences. How they are written:
- 駅(えき) is a word with its reading. Kanji without a reading are refused.
- ＿ is what the learner has to fill in, 〇 the word that changes. In English, "a 〇" becomes "a book",
  "an egg" or "water".

`uv run python -m app.content` prints every sentence with every word that can stand in it, for a review."""

import re
import unicodedata
from collections.abc import Iterator
from functools import lru_cache
from itertools import product
from pathlib import Path
from typing import Annotated, Any, Literal, NamedTuple

import yaml
from pydantic import AfterValidator, BaseModel, ConfigDict, Field, HttpUrl, model_validator

from app.core.config import REPO_ROOT

FOLDER = REPO_ROOT / "content"
GAP, SLOT = "＿", "〇"
Style = Literal["polite", "plain"]
# What is practised on its own.
Part = Literal["polite", "plain", "mix"]
# How a plain statement sounds, where that decides its ending.
Tone = Literal["neutral", "firm", "new"]
PARTS: tuple[Part, ...] = ("polite", "plain", "mix")

_KANJI = r"[㐀-鿿豈-﫿々ヶ]"
_READING = re.compile(rf"({_KANJI}+)\(([ぁ-ゖー]+)\)")
_IGNORED = re.compile(r"[\s。、．，.,?!〜～]")


class Piece(NamedTuple):
    text: str
    reading: str | None


def pieces(text: str) -> list[Piece]:
    """駅(えき)はどこ → 駅 with its reading, then はどこ without one."""
    found, end = [], 0
    for m in _READING.finditer(text):
        if m.start() > end:
            found.append(Piece(text[end : m.start()], None))
        found.append(Piece(m[1], m[2]))
        end = m.end()
    if end < len(text):
        found.append(Piece(text[end:], None))
    return found


def written(text: str) -> str:
    return "".join(p.text for p in pieces(text))


def kana(text: str) -> str:
    return "".join(p.reading or p.text for p in pieces(text))


def clean(answer: str) -> str:
    """Without what makes no difference: spaces, punctuation, full or half width."""
    return _IGNORED.sub("", unicodedata.normalize("NFKC", answer))


def _spellings(text: str) -> set[str]:
    """Every word in kanji or in kana, in any mixture."""
    choices = [(p.text, p.reading) if p.reading else (p.text,) for p in pieces(text)]
    return {clean("".join(parts)) for parts in product(*choices)}


def _has_readings(text: str) -> str:
    bare = re.search(_KANJI, "".join(p.text for p in pieces(text) if p.reading is None))
    if bare:
        raise ValueError(f"{bare[0]} has no reading in: {text}")
    return text


Japanese = Annotated[str, Field(min_length=1), AfterValidator(_has_readings)]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Word(_Strict):
    word: Japanese
    meaning: str
    groups: list[str] = Field(min_length=1)
    countable: bool = True
    # Other ways to write it on a card.
    also: list[str] = []
    # Whether a card in kana means this word. ぼうし can be a hat, but also "prevention".
    kana_is_clear: bool = True

    @property
    def id(self) -> str:
        return written(self.word)

    @property
    def spellings(self) -> set[str]:
        return {self.id, *self.also, *([kana(self.word)] if self.kana_is_clear else [])}

    def in_english(self, sentence: str) -> str:
        article = ("an " if re.match("(?!uni)[aeiou]", self.meaning) else "a ") if self.countable else ""
        text = re.sub(rf"\b[Aa] {SLOT}", article + self.meaning, sentence).replace(SLOT, self.meaning)
        return text[0].upper() + text[1:]


class _Exercise(_Strict):
    id: str = Field(pattern=r"^[a-z-]{1,30}$")
    style: Style
    # Belongs to the mix: the learner sees who they talk to, not which style is asked for.
    mix: bool = False
    tone: Tone | None = None
    english: str
    # The groups the word for 〇 may come from. Empty: the sentence always stays the same.
    words: list[str] = []
    why: Japanese

    @property
    def part(self) -> Part:
        return "mix" if self.mix else self.style

    def right(self) -> list[str]:
        raise NotImplementedError

    def in_other_style(self) -> list[str]:
        return []

    def solved(self, word: Word | None) -> str:
        """The whole sentence with the expected answer."""
        raise NotImplementedError

    def grade(self, answer: str, word: Word | None) -> Literal["right", "other_style", "wrong"]:
        if _among(self.right(), answer, word):
            return "right"
        if _among(self.in_other_style(), answer, word):
            return "other_style"
        return "wrong"


def _among(answers: list[str], given: str, word: Word | None) -> bool:
    # A Japanese keyboard writes かばん as 鞄 when the learner lets it.
    forms = [word.word, *word.also] if word else [SLOT]
    return any(clean(given) in _spellings(a.replace(SLOT, form)) for a in answers for form in forms)


class Choose(_Exercise):
    kind: Literal["choose"]
    sentence: Japanese
    answer: Japanese
    # Right in the other style, so it is offered as well, and the learner is told what is wrong with it.
    other_style: list[Japanese] = []
    wrong: list[Japanese] = Field(min_length=1)

    @property
    def options(self) -> list[str]:
        return [self.answer, *self.other_style, *self.wrong]

    def right(self) -> list[str]:
        return [self.answer]

    def in_other_style(self) -> list[str]:
        return list(self.other_style)

    def solved(self, word: Word | None) -> str:
        return fill(self.sentence.replace(GAP, self.answer), word)


class Order(_Exercise):
    kind: Literal["order"]
    parts: list[Japanese] = Field(min_length=3)
    also: list[list[Japanese]] = []

    def right(self) -> list[str]:
        return ["".join(parts) for parts in (self.parts, *self.also)]

    def solved(self, word: Word | None) -> str:
        return fill("".join(self.parts), word) + "。"


class Type(_Exercise):
    kind: Literal["type"]
    sentence: Japanese
    # What the answer has to contain, where the English alone would allow other sentences too. 〇 works here.
    using: Japanese | None = None
    # Follows `using` in the task: "Use ください, without a number."
    note: str | None = None
    answer: Japanese
    also: list[Japanese] = []
    other_style: list[Japanese] = []

    def right(self) -> list[str]:
        return [self.answer, *self.also]

    def in_other_style(self) -> list[str]:
        return list(self.other_style)

    def solved(self, word: Word | None) -> str:
        return fill(self.sentence.replace(GAP, self.answer), word)


Exercise = Annotated[Choose | Order | Type, Field(discriminator="kind")]


def fill(text: str, word: Word | None) -> str:
    return text.replace(SLOT, word.word) if word else text


class Reference(_Strict):
    name: str
    url: HttpUrl


class Example(_Strict):
    polite: Japanese
    # Empty when friends would say something quite different.
    plain: Japanese | None = None
    english: str


class Line(_Strict):
    who: Literal["you", "staff", "friend"]
    text: Japanese
    english: str


class Block(_Strict):
    text: Japanese
    gloss: str
    # Decides the colour. `dropped` is a word that is left out, `voice` the rising voice of a question.
    role: Literal["topic", "particle", "noun", "verb", "voice", "dropped"]
    # What this block does and why, in the scene where it is new. Goes on after the block: "は marks …".
    note: Japanese | None = None


class Group(_Strict):
    """Blocks that belong together. The label names what they do as one."""

    label: str | None = None
    blocks: list[Block] = Field(min_length=1)


class Sentence(_Strict):
    caption: Japanese | None = None
    groups: list[Group] = Field(min_length=1)


class Scene(_Strict):
    """One step of an explanation. It changes one thing about the sentence, to show what that does."""

    title: str
    # Drawn by frontend/src/lib/components/drawings/Scene.svelte.
    picture: Literal["tell", "ask-water", "ask-box"] | None = None
    says: Line | None = None
    sentences: list[Sentence] = Field(min_length=1)

    @property
    def blocks(self) -> list[Block]:
        return [b for s in self.sentences for g in s.groups for b in g.blocks]


class Scenes(_Strict):
    polite: list[Scene] = Field(min_length=1)
    plain: list[Scene] = Field(min_length=1)
    # Something worth knowing that belongs to none of the steps.
    tip: Japanese | None = None

    @model_validator(mode="after")
    def _check(self) -> "Scenes":
        for scenes, other in ((self.polite, "friend"), (self.plain, "staff")):
            if any(s.says and s.says.who == other for s in scenes):
                raise ValueError("polite is for staff, plain is for a friend")
            pictures = [s.picture for s in scenes if s.picture]
            if len(set(pictures)) != len(pictures):
                raise ValueError("shows the same picture twice")
            if any(s.says and not s.picture for s in scenes):
                raise ValueError("a speech bubble needs a picture")
        return self


class _PointFile(_Strict):
    title: str
    pattern: Japanese
    references: list[Reference]
    # A point explains itself with scenes, or with a rule and examples.
    scenes: Scenes | None = None
    rule: list[Japanese] = []
    examples: list[Example] = []
    exercises: list[Exercise] = Field(min_length=1)

    @model_validator(mode="after")
    def _check(self) -> "_PointFile":
        if len({r.url.host for r in self.references}) < 2:
            raise ValueError("needs two references of different origin")
        if (bool(self.rule), bool(self.examples)) != ((False, False) if self.scenes else (True, True)):
            raise ValueError("needs either scenes, or a rule with examples")
        ids = [e.id for e in self.exercises]
        if len(set(ids)) != len(ids):
            raise ValueError("two exercises have the same id")
        for e in self.exercises:
            sentence = "".join(e.parts) if isinstance(e, Order) else e.sentence
            if sentence.count(GAP) != (0 if isinstance(e, Order) else 1):
                raise ValueError(f"{e.id}: {GAP} belongs exactly once into a sentence with a gap")
            changing = sentence if isinstance(e, Order) else sentence + e.answer
            if not (bool(e.words) == (SLOT in changing) == (SLOT in e.english)):
                raise ValueError(f"{e.id}: {SLOT} and the groups of words belong together")
            if isinstance(e, Type) and e.note and not e.using:
                raise ValueError(f"{e.id}: a note needs `using` before it")
            if e.tone and (e.mix or e.style != "plain"):
                raise ValueError(
                    f"{e.id}: only plain has a tone, and in the mix it would give the style away"
                )
            if e.mix and not e.in_other_style():
                raise ValueError(
                    f"{e.id}: the mix is about the style, so it needs an answer in the other one"
                )
            wrong = [*e.in_other_style(), *(e.wrong if isinstance(e, Choose) else [])]
            if any(e.grade(w, None) == "right" for w in wrong):
                raise ValueError(f"{e.id}: an answer is right and wrong at once")
        return self


class Point(_PointFile):
    id: str

    @property
    def parts(self) -> list[Part]:
        used = {e.part for e in self.exercises}
        return [p for p in PARTS if p in used]

    def exercises_of(self, part: Part) -> list[Exercise]:
        return [e for e in self.exercises if e.part == part]


class Content(NamedTuple):
    points: dict[str, Point]
    words: dict[str, Word]

    def words_for(self, exercise: _Exercise) -> list[Word]:
        return [w for w in self.words.values() if set(w.groups) & set(exercise.words)]


def _read(path: Path) -> Any:
    try:
        found = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as e:
        raise ValueError(f"{path.name}: {e}") from None
    if not found:
        raise ValueError(f"{path.name} is empty")
    return found


def read(folder: Path) -> Content:
    bank = [Word.model_validate(w) for w in _read(folder / "words.yaml")]
    words = {w.id: w for w in bank}
    if len(words) != len(bank):
        raise ValueError("words.yaml has a word twice")
    order = _read(folder / "order.yaml")
    files = {p.stem for p in (folder / "grammar").glob("*.yaml")}
    if len(set(order)) != len(order) or set(order) != files:
        raise ValueError(f"order.yaml and the files in grammar/ differ: {sorted(set(order) ^ files)}")
    points = {}
    for name in order:
        try:
            points[name] = Point.model_validate({"id": name, **_read(folder / "grammar" / f"{name}.yaml")})
        except ValueError as e:
            raise ValueError(f"grammar/{name}.yaml: {e}") from None
    content = Content(points, words)
    groups = {g for w in bank for g in w.groups}
    for point in points.values():
        for exercise in point.exercises:
            if missing := set(exercise.words) - groups:
                raise ValueError(f"grammar/{point.id}.yaml, {exercise.id}: no words for {sorted(missing)}")
    return content


@lru_cache
def load() -> Content:
    return read(FOLDER)


def _sentences(content: Content) -> Iterator[str]:
    for point in content.points.values():
        yield f"\n# {point.id}: {point.title}"
        for style in ("polite", "plain") if point.scenes else ():
            for scene in getattr(point.scenes, style):
                yield f"\n## {style}, picture {scene.picture}: {scene.title}"
                if scene.says:
                    yield f"{scene.says.who}: {scene.says.text}  {scene.says.english}"
                for s in scene.sentences:
                    groups = (
                        f"[{g.label or ''}] "
                        + " | ".join(f"{b.text} = {b.gloss} ({b.role})" for b in g.blocks)
                        for g in s.groups
                    )
                    yield f"{s.caption or '-'}: {' '.join(groups)}"
                yield from (f"{b.text} {b.note}" for b in scene.blocks if b.note)
        if point.scenes and point.scenes.tip:
            yield f"\nGood to know: {point.scenes.tip}"
        for e in point.exercises:
            kinds = (e.kind, e.style, "mix" if e.mix else None, e.tone)
            yield f"\n## {e.id} ({', '.join(k for k in kinds if k)})"
            yield f"right: {' | '.join(e.right())}   other style: {' | '.join(e.in_other_style()) or '-'}"
            if isinstance(e, Choose):
                yield f"wrong: {' | '.join(e.wrong)}"
            words: list[Word | None] = [*content.words_for(e)]
            for word in words or [None]:
                yield f"{e.solved(word)}  {word.in_english(e.english) if word else e.english}"


if __name__ == "__main__":
    print("\n".join(_sentences(load())))
