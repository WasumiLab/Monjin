"""What a program can check in the teaching material. Whether the Japanese is right, a reviewer checks."""

import shutil

import pytest

from app import content
from app.content import FOLDER, Choose, Word, clean, fill, kana, pieces, written
from app.models.grammar import ANSWER_MAX, EXERCISE_MAX, WORD_MAX
from app.services.grammar_service import WORDS_AT_LEAST

LOADED = content.load()
EXERCISES = [(p, e) for p in LOADED.points.values() for e in p.exercises]
NAMES = [f"{p.id}/{e.id}" for p, e in EXERCISES]


@pytest.fixture
def folder(tmp_path):
    return shutil.copytree(FOLDER, tmp_path / "content")


def test_readings():
    assert pieces("駅(えき)はどこ") == [("駅", "えき"), ("はどこ", None)]
    assert (written("お茶(ちゃ)をください"), kana("お茶(ちゃ)をください")) == (
        "お茶をください",
        "おちゃをください",
    )


@pytest.mark.parametrize(
    ("sentence", "meaning", "countable", "expected"),
    [
        ("This is a 〇.", "book", True, "This is a book."),
        ("This is a 〇.", "egg", True, "This is an egg."),
        ("This is a 〇.", "university", True, "This is a university."),
        ("A 〇, please.", "apple", True, "An apple, please."),
        ("A 〇, please.", "water", False, "Water, please."),
        ("Where is the 〇?", "station", True, "Where is the station?"),
        ("This is my 〇. That is my 〇 too.", "book", True, "This is my book. That is my book too."),
    ],
)
def test_english(sentence, meaning, countable, expected):
    word = Word(word="ほん", meaning=meaning, groups=["x"], countable=countable)
    assert word.in_english(sentence) == expected


@pytest.mark.parametrize(("point", "exercise"), EXERCISES, ids=NAMES)
def test_every_answer_that_is_listed_is_graded_like_that(point, exercise):
    fitting = LOADED.words_for(exercise)
    assert not exercise.words or len(fitting) >= WORDS_AT_LEAST
    words: list[Word | None] = [*fitting] or [None]
    for word in words:
        for right in exercise.right():
            for spelled in (written, kana):
                assert exercise.grade(spelled(fill(right, word)), word) == "right"
        for other in exercise.in_other_style():
            assert exercise.grade(written(other), word) == "other_style"
        if isinstance(exercise, Choose):
            assert {exercise.grade(written(w), word) for w in exercise.wrong} == {"wrong"}
        assert content.GAP not in exercise.solved(word) and content.SLOT not in exercise.solved(word)
    assert len(f"{point.id}/{exercise.id}") <= EXERCISE_MAX
    assert all(len(written(fill(r, w))) <= ANSWER_MAX for r in exercise.right() for w in words)


def test_words_fit_into_the_database():
    assert max(map(len, LOADED.words)) <= WORD_MAX


def test_no_spelling_stands_for_two_words():
    spellings = [s for w in LOADED.words.values() for s in w.spellings]
    assert len(spellings) == len(set(spellings))


def test_what_makes_no_difference_in_an_answer():
    assert clean(" です。") == clean("です ？") == "です"
    assert clean("ﾃﾚﾋﾞ") == "テレビ"


def test_an_empty_file_is_named(folder):
    (folder / "grammar/doko.yaml").write_text("")
    with pytest.raises(ValueError, match="doko.yaml is empty"):
        content.read(folder)


@pytest.mark.parametrize(
    ("file", "old", "new", "message"),
    [
        ("grammar/desu.yaml", "本(ほん)です。", "本です。", "本 has no reading"),
        ("grammar/desu.yaml", "これ＿〇です。", "これ〇です。", "exactly once"),
        ("grammar/desu.yaml", "wrong: [を, か]", "wrong: [を, は]", "right and wrong"),
        ("grammar/desu.yaml", "id: statement", "id: topic", "same id"),
        ("grammar/desu.yaml", "words: [thing, food, drink]", "words: [animal]", "no words for"),
        ("grammar/desu.yaml", "why:", "wy:", "desu.yaml"),
        ("grammar/janai.yaml", "guidetojapanese.org", "www.tofugu.com", "different origin"),
        ("grammar/desu.yaml", "title: Say", "title: Say: ", "desu.yaml"),
        ("grammar/kudasai.yaml", "    using: ください\n", "", "a note needs"),
        ("order.yaml", "- doko", "- dokko", "doko"),
        ("words.yaml", "word: ペン,", "word: ノート,", "twice"),
    ],
)
def test_mistakes_in_the_files_are_named(folder, file, old, new, message):
    path = folder / file
    text = path.read_text(encoding="utf-8")
    assert old in text
    path.write_text(text.replace(old, new), encoding="utf-8")
    with pytest.raises(ValueError, match=message):
        content.read(folder)
