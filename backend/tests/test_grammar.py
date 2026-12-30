from datetime import timedelta

import pytest
from sqlalchemy import select

from app import content
from app.core.time import utcnow
from app.models import AnkiMapping, GrammarAnswer, GrammarCard, GrammarMark, Vocab
from app.services import grammar_service
from tests.conftest import MAPPING
from tests.test_profile import PROFILE

LESSON = "/api/grammar/desu/polite/lesson"
DESU = content.load().points["desu"]
EXERCISES = {e.id: e for e in DESU.exercises_of("polite")}
PARTS = [(p.id, part) for p in content.load().points.values() for part in p.parts]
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


def go_through(client, clock, params=None, times=2, part="polite"):
    """Answers everything right until the part ends, each exercise so many `times`. Returns the exercises in
    the order they came."""
    seen = []
    url = f"/api/grammar/desu/{part}/lesson"
    while (lesson := client.get(url, params=params).json())["exercise"]:
        seen.append(lesson["exercise"]["id"])
        assert len(seen) < 50, "the lesson never ends"
        assert answer(client, lesson["exercise"]).json()["result"] == "right"
        clock.now += timedelta(seconds=10)
    assert lesson["done"] == lesson["total"] == times * len(DESU.exercises_of(part))
    return seen


def with_word(client):
    """Answers until an exercise comes that has a changing word."""
    while not (shown := client.get(LESSON).json()["exercise"])["word"]:
        answer(client, shown)
    return shown


def part_of(client, part="polite", point="desu"):
    points = {p["id"]: p for p in client.get("/api/grammar").json()}
    [found] = [p for p in points[point]["parts"] if p["part"] == part]
    assert found in client.get(f"/api/grammar/{point}").json()["parts"]
    return found


def finished(client, part="polite", point="desu"):
    found = part_of(client, part, point)
    return found["growth"] == 3 and not found["moss"]


def test_a_lesson_asks_everything_twice(client, clock):
    assert not part_of(client)["started"]
    answer(client, client.get(LESSON).json()["exercise"])
    assert client.get(LESSON).json()["done"] == 1
    seen = go_through(client, clock)
    assert seen == [*EXERCISES, *EXERCISES][1:]
    assert finished(client) and not part_of(client, point="janai")["started"]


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
    assert part_of(client)["started"] and not finished(client)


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
@pytest.mark.parametrize(("point", "part"), PARTS)
def test_an_exercise_changes_its_word_every_time(client, clock, cards, monkeypatch, point, part, known):
    monkeypatch.setattr(grammar_service, "_stop_if_closed", lambda *_: None)
    cards(*((word, reading, "mature") for word, reading in known))
    words: dict[str, list[str]] = {}
    since = None
    for _ in range(3):  # the lesson, then practising it again
        while shown := client.get(f"/api/grammar/{point}/{part}/lesson", params=since).json()["exercise"]:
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
        shown = with_word(client)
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
    assert with_word(client)["word"] == {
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
    assert finished(client)
    assert client.get(LESSON).json()["exercise"]["id"] == shown["id"]


@pytest.mark.parametrize(("furigana", "shown"), [("all", "みず"), ("unknown", None), ("off", None)])
def test_readings_as_the_learner_wants_them(client, cards, furigana, shown):
    cards(("水", "みず", "mature"))
    client.put("/api/profile", json={**PROFILE, "furigana": furigana})
    known, unknown = client.get("/api/grammar/janai").json()["examples"][:2]
    assert {p["text"]: p["reading"] for p in known["polite"]}["水"] == shown
    assert {p["text"]: p["reading"] for p in unknown["polite"]}["本"] == (
        None if furigana == "off" else "ほん"
    )


@pytest.mark.parametrize(("furigana", "shown"), [("all", "ちゃ"), ("unknown", None), ("off", None)])
def test_readings_in_the_pictures(client, cards, furigana, shown):
    cards(("お茶", "おちゃ", "mature"))
    client.put("/api/profile", json={**PROFILE, "furigana": furigana})
    scene = client.get("/api/grammar/desu").json()["scenes"]["polite"][0]
    for text in (scene["says"]["text"], scene["sentences"][0]["groups"][1]["blocks"][0]["text"]):
        assert {p["text"]: p["reading"] for p in text}["茶"] == shown


def test_every_text_of_the_explanation_is_looked_up(monkeypatch):
    """A word that stands nowhere else, or its reading would never disappear."""

    def scene(bubble, caption, text, note):
        return {
            "title": "x",
            "picture": "tell",
            "says": {"who": "you", "text": bubble, "english": "x"},
            "sentences": [
                {
                    "caption": caption,
                    "groups": [{"blocks": [{"text": text, "gloss": "x", "role": "noun", "note": note}]}],
                }
            ],
        }

    scenes = content.Scenes.model_validate(
        {
            "polite": [scene("犬(いぬ)", "猫(ねこ)", "鳥(とり)", "馬(うま)")],
            "plain": [scene("牛(うし)", "虫(むし)", "花(はな)", "森(もり)")],
            "tip": "空(そら)",
        }
    )
    changed = content.load()._replace(points={"desu": DESU.model_copy(update={"scenes": scenes})})
    monkeypatch.setattr(grammar_service, "load", lambda: changed)
    assert set("犬猫鳥馬牛虫花森空") <= set(grammar_service._words_in_texts.__wrapped__())


@pytest.mark.parametrize(("furigana", "shown"), [("all", True), ("unknown", True), ("off", False)])
def test_a_word_with_two_readings_keeps_them(client, cards, furigana, shown):
    cards(("何", "なに", "mature"))
    client.put("/api/profile", json={**PROFILE, "furigana": furigana})
    scenes = client.get("/api/grammar/desu").json()["scenes"]
    for style, reading in (("polite", "なん"), ("plain", "なに")):
        read = {p["text"]: p["reading"] for p in scenes[style][-1]["says"]["text"]}
        assert read["何"] == (reading if shown else None)


@pytest.mark.parametrize(("card", "shown"), [("みず", "みず"), ("お水", None), ("水", None)])
def test_a_card_in_kana_does_not_teach_the_kanji(client, cards, card, shown):
    cards((card, None, "mature"))
    client.put("/api/profile", json=PROFILE)
    exercise = with_word(client)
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
    assert client.get("/api/grammar/nothing/polite/lesson").status_code == 404
    assert client.get("/api/grammar/janai/mix/lesson").status_code == 404
    assert client.get("/api/grammar/desu/nothing/lesson").status_code == 422
    assert client.get(LESSON, params={"since": "2026-01-01T00:00:00"}).status_code == 422


def test_the_mark_grows_with_every_kind_of_exercise(client, clock):
    assert part_of(client)["growth"] == 0
    grown = []
    while (lesson := client.get(LESSON).json())["exercise"]:
        grown.append(lesson["part"]["growth"])
        answer(client, lesson["exercise"])
        clock.now += timedelta(seconds=10)
    grown.append(lesson["part"]["growth"])
    assert sorted(grown) == grown and set(grown) == {0, 1, 2, 3}
    # The first kind is complete before the others are.
    assert grown.index(1) == len(EXERCISES) + sum(e.kind == "choose" for e in EXERCISES.values())


@pytest.mark.parametrize("order", [("polite", "plain"), ("plain", "polite")])
def test_the_mix_opens_after_both_styles(client, clock, order):
    mix = {"id": "mix-what-staff", "word": None, "turn": 0}

    def closed():
        lesson = client.get("/api/grammar/desu/mix/lesson").status_code
        assert part_of(client, "mix")["open"] == (lesson == 200)
        return lesson == 400

    assert closed() and answer(client, mix).status_code == 400
    go_through(client, clock, part=order[0])
    assert closed() and answer(client, mix).status_code == 400
    go_through(client, clock, part=order[1])
    assert not closed()
    go_through(client, clock, part="mix")
    assert finished(client, "mix")


@pytest.fixture
def add_later(monkeypatch):
    """Exercises that come into the material after a part was finished."""

    def add(part, *names):
        first = DESU.exercises_of(part)[0]
        new = [first.model_copy(update={"id": name}) for name in names]
        point = DESU.model_copy(update={"exercises": [*content.load().points["desu"].exercises, *new]})
        changed = content.load()._replace(points={**content.load().points, "desu": point})
        monkeypatch.setattr(grammar_service, "load", lambda: changed)
        monkeypatch.setattr(content, "load", lambda: changed)

    return add


def test_an_earned_mark_stays_and_is_overgrown_by_new_exercises(client, clock, new_session, add_later):
    go_through(client, clock)
    go_through(client, clock, part="plain")
    with new_session() as db:
        before = {m.part: m.earned_at for m in db.scalars(select(GrammarMark))}
    assert set(before) == {"desu/polite", "desu/plain"}

    add_later("polite", "later-a", "later-b")
    moss = [part_of(client)["moss"]]
    assert part_of(client)["growth"] == 3 and part_of(client, "mix")["open"]
    while shown := client.get(LESSON).json()["exercise"]:
        assert shown["id"].startswith("later")
        answer(client, shown)
        clock.now += timedelta(seconds=10)
        moss.append(part_of(client)["moss"])
    assert moss == [2, 2, 2, 1, 0]

    # Exercises that come even later are new again, compared with all that was done by then.
    add_later("polite", "later-c")
    assert part_of(client)["moss"] == 2
    with new_session() as db:
        assert {m.part: m.earned_at for m in db.scalars(select(GrammarMark))} == before


@pytest.mark.parametrize("ending", ["", "だ", "だよ"])
def test_every_plain_ending_can_be_typed_in_the_mix(client, clock, monkeypatch, ending):
    monkeypatch.setattr(grammar_service, "_stop_if_closed", lambda *_: None)
    shown = None
    while not shown or shown["id"] != "mix-write-statement-friend":
        if shown:
            answer(client, shown)
        shown = client.get("/api/grammar/desu/mix/lesson").json()["exercise"]
    # The task names the word: the exercise is about the ending, not about remembering it.
    word = content.load().words[shown["word"]["id"]]
    assert [(p["text"], p["reading"]) for p in shown["using"]] == content.pieces(word.word)
    assert answer(client, shown, answer=word.id + ending).json()["result"] == "right"


@pytest.mark.parametrize(
    ("given", "result"), [("だよ", "right"), ("よ", "wrong"), ("だ", "wrong"), ("です", "other_style")]
)
def test_only_the_ending_that_fits_the_tone_is_right(client, clock, given, result):
    shown = {"id": "write-friend-statement", "word": {"id": "水"}, "turn": 0}
    assert answer(client, shown, answer=given).json()["result"] == result


def reset(client, scope, point="desu"):
    return client.post(f"/api/grammar/{point}/reset", json={"scope": scope}).status_code


def test_a_reset_starts_the_lesson_anew(client, clock, new_session):
    go_through(client, clock)
    go_through(client, clock, part="plain")
    answer(client, client.get("/api/grammar/desu/mix/lesson").json()["exercise"])
    with new_session() as db:
        answers = len(db.scalars(select(GrammarAnswer)).all())
    assert reset(client, "only") == 204
    for part in ("polite", "plain", "mix"):
        found = part_of(client, part)
        assert (found["started"], found["done"], found["growth"], found["moss"]) == (False, 0, 0, 0)
        assert found["open"] == (part != "mix")
    with new_session() as db:
        assert not db.scalars(select(GrammarMark)).all()
        assert len(db.scalars(select(GrammarAnswer)).all()) == answers
    assert go_through(client, clock) == [*EXERCISES, *EXERCISES]
    assert finished(client)


@pytest.mark.parametrize(("scope", "left"), [("only", [0, 2, 3]), ("onward", [0]), ("all", [])])
def test_how_far_a_reset_goes(client, clock, scope, left):
    names = list(content.load().points)[:4]
    for name in names:
        shown = client.get(f"/api/grammar/{name}/polite/lesson").json()["exercise"]
        assert answer(client, shown, point=name).status_code == 200
    assert reset(client, scope, names[1]) == 204
    assert [i for i, name in enumerate(names) if part_of(client, point=name)["started"]] == left


def test_a_reset_also_forgets_exercises_that_left_the_material(client, new_session):
    learned = {"state": 2, "step": None, "stability": 1, "difficulty": 5, "answers": 2}
    names = ["desu/gone", "desu-more/topic"]
    with new_session() as db:
        for name in names:
            user_id = int(client.headers["x-monjin-account"])
            db.add(GrammarCard(user_id=user_id, exercise=name, due=utcnow(), last_review=utcnow(), **learned))
        db.commit()
    assert reset(client, "only") == 204
    with new_session() as db:
        assert list(db.scalars(select(GrammarCard.exercise))) == names[1:]


def test_a_mistake_before_a_reset_does_not_bring_its_word_back(client, clock):
    missed = with_word(client)
    answer(client, missed, right=False)
    reset(client, "only")
    again = with_word(client)
    assert again["id"] == missed["id"] and again["turn"] == 0
    assert again["word"] != missed["word"]


def test_a_page_from_before_a_reset(client, clock):
    first = client.get(LESSON).json()["exercise"]
    answer(client, first, right=False)
    clock.now += timedelta(minutes=2)
    old = client.get(LESSON).json()["exercise"]
    assert (old["id"], old["turn"]) == (first["id"], 1)
    reset(client, "only")
    assert answer(client, old).status_code == 409
    assert not part_of(client)["started"]


def test_a_reset_that_makes_no_sense(client):
    assert reset(client, "only", "nothing") == 404
    assert reset(client, "nothing") == 422
