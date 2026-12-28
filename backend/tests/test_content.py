"""What a program can check in the teaching material. Whether the Japanese is right, a reviewer checks."""

import shutil

import pytest
import yaml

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
            assert exercise.grade(written(fill(other, word)), word) == "other_style"
        if isinstance(exercise, Choose):
            assert {exercise.grade(written(fill(w, word)), word) for w in exercise.wrong} == {"wrong"}
        assert content.GAP not in exercise.solved(word) and content.SLOT not in exercise.solved(word)
    assert len(f"{point.id}/{exercise.id}") <= EXERCISE_MAX
    assert all(len(written(fill(r, w))) <= ANSWER_MAX for r in exercise.right() for w in words)


def test_a_word_can_be_typed_in_every_way_it_is_written():
    exercise = next(e for e in LOADED.points["desu"].exercises if e.id == "mix-write-statement-staff")
    for word in LOADED.words_for(exercise):
        for form in (written(word.word), kana(word.word), *word.also):
            assert exercise.grade(f"{form}です", word) == "right"
            assert exercise.grade(f"{form}だ", word) == "other_style"
    assert exercise.grade("水です", LOADED.words["本"]) == "wrong"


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
        ("grammar/janai.yaml", "本(ほん)じゃないです。", "本じゃないです。", "本 has no reading"),
        ("grammar/desu.yaml", "これ＿〇です。", "これ〇です。", "exactly once"),
        ("grammar/desu.yaml", "wrong: [を, か]", "wrong: [を, は]", "right and wrong"),
        ("grammar/desu.yaml", "id: statement", "id: topic", "same id"),
        ("grammar/desu.yaml", "words: [thing, food, drink]", "words: [animal]", "no words for"),
        ("grammar/desu.yaml", "who: staff", "who: friend", "polite is for staff"),
        ("grammar/desu.yaml", "    other_style: [これ、何(なに)？]\n", "", "the mix is about the style"),
        (
            "grammar/desu.yaml",
            "scenes:",
            "rule: [これ]\nexamples: [{polite: これ, english: x}]\nscenes:",
            "either",
        ),
        ("grammar/desu.yaml", "scenes:", "rule: [これ]\nscenes:", "either"),
        ("grammar/desu.yaml", "picture: ask-box", "picture: ask-water", "same picture twice"),
        ("grammar/desu.yaml", "      picture: ask-box\n", "", "needs a picture"),
        ("grammar/desu.yaml", "id: mix-what-friend\n", "id: mix-what-friend\n    tone: firm\n", "only plain"),
        ("grammar/desu.yaml", "id: what\n", "id: what\n    tone: firm\n", "only plain has a tone"),
        ("grammar/desu.yaml", "why:", "wy:", "desu.yaml"),
        ("grammar/janai.yaml", "guidetojapanese.org", "www.tofugu.com", "different origin"),
        ("grammar/desu.yaml", "title: What", "title: What: ", "desu.yaml"),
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


def test_a_point_without_any_explanation_is_named(folder):
    path = folder / "grammar/janai.yaml"
    point = yaml.safe_load(path.read_text(encoding="utf-8"))
    del point["rule"], point["examples"]
    path.write_text(yaml.safe_dump(point, allow_unicode=True), encoding="utf-8")
    with pytest.raises(ValueError, match="needs either scenes"):
        content.read(folder)
