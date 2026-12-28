from datetime import timedelta

import pytest
from sqlalchemy import select

from app import content
from app.core.time import utcnow
from app.models import AnkiMapping, GrammarAnswer, GrammarCard, Vocab
from app.services import grammar_service
from tests.conftest import MAPPING
from tests.test_profile import PROFILE

LESSON = "/api/grammar/desu/lesson"
EXERCISES = {e.id: e for e in content.load().points["desu"].exercises}
KNOWN_ENOUGH = [("本", None), ("水", None), ("魚", None), ("お茶", None), ("車", None)]


@pytest.fixture
def clock(monkeypatch):
    """The time as the lessons see it. Move it with `clock.now += …`."""

    class Clock:
        now = utcnow()

    monkeypatch.setattr(grammar_service, "utcnow", lambda: Clock.now)
    return Clock


@pytest.fixture
def cards(client, new_session):
    """Puts words into the learner's deck: (word, reading, state)."""
    user_id = int(client.headers["x-monjin-account"])

    def add(*words):
        with new_session() as db:
            deck = AnkiMapping(user_id=user_id, **MAPPING)
            db.add(deck)
            db.flush()
            numbers = {"interval_days": 0, "reps": 0, "lapses": 0, "suspended": False, "meaning": "x"}
            for i, (word, reading, state) in enumerate(words):
                ids = {"user_id": user_id, "mapping_id": deck.id, "anki_note_id": i}
                db.add(Vocab(word=word, reading=reading, state=state, **ids, **numbers))
            db.commit()

    return add


def answer(client, shown, right=True, point="desu", **changes):
    exercise = next(e for e in content.load().points[point].exercises if e.id == shown["id"])
    given = exercise.right()[0] if right else "ちがう"
    word = shown["word"] and shown["word"]["id"]
    given = content.written(content.fill(given, content.load().words.get(word)))
    body = {"exercise": shown["id"], "word": word, "answer": given, "turn": shown["turn"], **changes}
    return client.post(f"/api/grammar/{point}/answers", json=body)


def go_through(client, clock, params=None, times=2):
    """Answers everything right until the lesson ends, each exercise so many `times`. Returns the exercises in
    the order they came."""
    seen = []
    while (lesson := client.get(LESSON, params=params).json())["exercise"]:
        seen.append(lesson["exercise"]["id"])
        assert len(seen) < 50, "the lesson never ends"
        assert answer(client, lesson["exercise"]).json()["result"] == "right"
        clock.now += timedelta(seconds=10)
    assert lesson["done"] == lesson["total"] == times * len(EXERCISES)
    return seen


def states(client):
    return {p["id"]: p["state"] for p in client.get("/api/grammar").json()}


def test_a_lesson_asks_everything_twice(client, clock):
    assert set(states(client).values()) == {"new"}
    answer(client, client.get(LESSON).json()["exercise"])
    assert client.get(LESSON).json()["done"] == 1
    seen = go_through(client, clock)
    assert seen == [*EXERCISES, *EXERCISES][1:]
    assert states(client)["desu"] == "done" and states(client)["janai"] == "new"


def test_a_mistake_comes_back_with_the_same_sentence(client, clock):
    first = client.get(LESSON).json()["exercise"]
    out = answer(client, first, right=False).json()
    assert out["result"] == "wrong" and "＿" not in "".join(p["text"] for p in out["solution"])
    clock.now += timedelta(seconds=30)
    second = client.get(LESSON).json()["exercise"]
    assert second["id"] != first["id"]
    clock.now += timedelta(seconds=30)
    again = client.get(LESSON).json()["exercise"]
    assert (again["id"], again["word"], again["turn"]) == (first["id"], first["word"], 1)
    answer(client, again)
    assert states(client)["desu"] == "started"


def test_a_mistake_is_not_forgotten_over_many_other_exercises(client, clock, monkeypatch):
    monkeypatch.setattr(grammar_service, "ANSWERS_LOOKED_AT", 1)
    answer(client, client.get(LESSON).json()["exercise"])
    missed = client.get(LESSON).json()["exercise"]
    answer(client, missed, right=False)
    for _ in range(2):
        answer(client, client.get(LESSON).json()["exercise"])
    clock.now += timedelta(minutes=1)
    again = client.get(LESSON).json()["exercise"]
    assert (again["id"], again["word"]) == (missed["id"], missed["word"])


@pytest.mark.parametrize("known", [[], KNOWN_ENOUGH], ids=["few words", "as many words as exercises"])
@pytest.mark.parametrize("point", content.load().points)
def test_an_exercise_changes_its_word_every_time(client, clock, cards, point, known):
    cards(*((word, reading, "mature") for word, reading in known))
    words: dict[str, list[str]] = {}
    since = None
    for _ in range(3):  # the lesson, then practising it again
        while shown := client.get(f"/api/grammar/{point}/lesson", params=since).json()["exercise"]:
            if shown["word"]:
                words.setdefault(shown["id"], []).append(shown["word"]["id"])
            answer(client, shown, point=point)
            clock.now += timedelta(seconds=10)
        since = {"since": clock.now.isoformat()}
    for used in words.values():
        assert len(used) == 4 and len(set(used)) == 4, words


@pytest.mark.parametrize(
    ("word", "known"),
    [("がっこう", True), ("学校", True), ("ぼうし", False), ("帽子", True), ("入り口", True)],
)
def test_cards_written_another_way(word, known):
    assert any(word in w.spellings for w in content.load().words.values()) == known


def test_the_words_the_learner_knows_come_first(client, clock, cards):
    cards(
        ("牛乳", "ぎゅうにゅう", "young"),
        ("椅子", None, "mature"),  # written another way than in the word bank
        ("水", "みず [0]", "learning"),
        ("本", "ほん", "new"),
        ("駅", "えき", "mature"),  # fits no sentence of this point
    )
    words = []
    for _ in range(5):
        shown = client.get(LESSON).json()["exercise"]
        words.append((shown["word"]["id"], shown["word"]["known"]))
        answer(client, shown)
        clock.now += timedelta(seconds=1)
    assert words[:3] == [("いす", True), ("牛乳", True), ("水", True)]
    assert words[3] == ("本", False) and words[4] == words[0]


@pytest.mark.parametrize(
    ("reading", "known"),
    [("ほん", True), ("ホン", True), ("ほん、もと", True), ("もと", False), (None, True), ("hon", True)],
)
def test_a_card_with_another_reading_is_another_word(client, cards, reading, known):
    cards(("本", reading, "mature"))
    assert client.get(LESSON).json()["exercise"]["word"] == {
        "id": "本",
        "reading": "ほん",
        "meaning": "book",
        "known": known,
    }


@pytest.mark.parametrize(
    ("given", "result"),
    [("です", "right"), (" です。", "right"), ("だ", "other_style"), ("ですか", "wrong"), ("。", "wrong")],
)
def test_grading(client, clock, given, result):
    shown = {"id": "write-statement", "word": {"id": "水"}, "turn": 0}
    out = answer(client, shown, answer=given).json()
    assert out["result"] == result
    assert "".join(p["text"] for p in out["solution"]) == "これは水です。"


def test_the_parts_of_an_order_exercise(client, clock):
    while (shown := client.get(LESSON).json()["exercise"])["kind"] != "order":
        answer(client, shown)
    parts = ["".join(p["text"] for p in option) for option in shown["options"]]
    assert sorted(parts) == sorted(["これは", shown["word"]["id"], "です", "か"])
    assert parts != ["これは", shown["word"]["id"], "です", "か"]
    assert client.get(LESSON).json()["exercise"]["options"] == shown["options"]


def test_an_answer_counts_once(client, clock, new_session):
    shown = client.get(LESSON).json()["exercise"]
    assert answer(client, shown).status_code == 200
    assert answer(client, shown).status_code == 409
    with new_session() as db:
        assert len(db.scalars(select(GrammarAnswer)).all()) == 1
        assert db.scalars(select(GrammarCard)).one().answers == 1


def test_practising_a_finished_point_again(client, clock):
    go_through(client, clock)
    assert client.get(LESSON).json()["exercise"] is None
    clock.now += timedelta(hours=1)
    since = {"since": client.get("/api/grammar/desu").json()["now"]}
    assert client.get(LESSON, params=since).json()["done"] == 0
    assert go_through(client, clock, since, times=1) == [*EXERCISES]


def test_a_finished_exercise_is_due_on_another_day(client, clock, new_session):
    go_through(client, clock)
    with new_session() as db:
        assert all(c.due - clock.now > timedelta(hours=23) for c in db.scalars(select(GrammarCard)))


def test_forgetting_later_does_not_undo_a_finished_point(client, clock):
    go_through(client, clock)
    clock.now += timedelta(days=30)
    shown = client.get(LESSON, params={"since": clock.now.isoformat()}).json()["exercise"]
    answer(client, shown, right=False)
    assert states(client)["desu"] == "done"
    assert client.get(LESSON).json()["exercise"]["id"] == shown["id"]


@pytest.mark.parametrize(("furigana", "shown"), [("all", "みず"), ("unknown", None), ("off", None)])
def test_readings_as_the_learner_wants_them(client, cards, furigana, shown):
    cards(("水", "みず", "mature"))
    client.put("/api/profile", json={**PROFILE, "furigana": furigana})
    example = client.get("/api/grammar/desu").json()["examples"][0]
    assert {p["text"]: p["reading"] for p in example["polite"]}["水"] == shown
    other = client.get("/api/grammar/desu").json()["examples"][2]
    assert {p["text"]: p["reading"] for p in other["polite"]}["本"] == (None if furigana == "off" else "ほん")


@pytest.mark.parametrize(("card", "shown"), [("みず", "みず"), ("お水", None), ("水", None)])
def test_a_card_in_kana_does_not_teach_the_kanji(client, cards, card, shown):
    cards((card, None, "mature"))
    client.put("/api/profile", json=PROFILE)
    exercise = client.get(LESSON).json()["exercise"]
    assert exercise["word"]["id"] == "水" and exercise["word"]["known"]
    assert {p["text"]: p["reading"] for p in exercise["sentence"]}["水"] == shown


@pytest.mark.parametrize(
    ("changes", "status"),
    [
        ({"exercise": "nothing"}, 404),
        ({"word": "駅"}, 400),
        ({"word": None}, 400),
        ({"answer": ""}, 422),
        ({"answer": "あ" * 101}, 422),
        ({"answer": "で\0す"}, 200),
    ],
)
def test_answers_that_make_no_sense(client, clock, changes, status):
    shown = {"id": "write-statement", "word": {"id": "水"}, "turn": 0}
    assert answer(client, shown, **changes).status_code == status


def test_a_point_that_does_not_exist(client):
    assert client.get("/api/grammar/nothing").status_code == 404
    assert client.get("/api/grammar/nothing/lesson").status_code == 404
    assert client.get(LESSON, params={"since": "2026-01-01T00:00:00"}).status_code == 422
