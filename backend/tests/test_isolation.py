"""Nobody reaches the data of another user. Every endpoint needs a case here, or a reason why it has none.

Each case runs twice, once with a second user in the database and once without. The answers must be the
same, and nothing of the second user may change. The same cases then run without the owner filter and must
fail, which proves that they would notice a missing one.
"""

import inspect
import sys
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path
from typing import Any

import fastapi.routing
import pytest
from fastapi.routing import APIRoute, iter_route_contexts
from sqlalchemy import select, text, true

from app.core.db import Base
from app.core.time import utcnow
from app.daos import account_dao, grammar_dao, owner, profile_dao, vocab_dao
from app.main import app
from app.models import (
    AnkiMapping,
    Assessment,
    GrammarAnswer,
    GrammarCard,
    GrammarMark,
    LoginSession,
    Owned,
    PasswordReset,
    Profile,
    SyncRun,
    Vocab,
)
from app.routers.access import Route
from tests.conftest import MAPPING, PASSWORD
from tests.test_profile import PROFILE

NEW_PASSWORD = "eight green frogs"
# Set up by the second user only. When the first one saves a deck of this name, it has to be another row.
THEIR_DECK = {**MAPPING, "deck": "Test::Core"}


@dataclass
class Case:
    method: str
    route: str
    json: Any = None  # or a function that builds it
    params: Any = None
    # The first user has nothing yet. A query that returns the first row it finds then shows the other's.
    new_here: bool = False
    # The id in the path or the body is one of the second user's.
    theirs: type[Base] | None = None
    # What the answer to such an id is.
    refused: int = 404

    def __str__(self) -> str:
        extra = " (new)" if self.new_here else " (theirs)" if self.theirs else ""
        return f"{self.method} {self.route}{extra}"


def sync_into(db, user_id: int) -> dict[str, Any]:
    """What a page sends to put a word into the deck of this user, or into one that doesn't exist."""
    deck = db.scalars(select(AnkiMapping).filter_by(user_id=user_id)).first()
    last = db.scalars(select(SyncRun).filter_by(user_id=user_id)).first()
    setup = {"id": deck.id, "deck": deck.deck} if deck else {"id": 4711, "deck": THEIR_DECK["deck"]}
    fields = {"Expression": "水", "Reading": "みず", "Meaning": "water"}
    cards = [{"type": 0, "queue": 0, "interval": 0, "reps": 0, "lapses": 0}]
    notes = [{"id": 1, "fields": fields, "cards": cards}]
    return {"last_sync": last and last.id, "decks": [{**MAPPING, **setup, "notes": notes}]}


CASES = [
    Case("GET", "/api/anki/mappings"),
    Case("PUT", "/api/anki/mappings", json={**THEIR_DECK, "reading_field": None}),
    Case("DELETE", "/api/anki/mappings/{mapping_id}", theirs=AnkiMapping),
    Case("POST", "/api/anki/sync", json=sync_into),
    # Without a deck of their own, theirs would be the only one to compare with.
    Case("POST", "/api/anki/sync", json=sync_into, new_here=True, theirs=AnkiMapping, refused=409),
    Case("GET", "/api/vocab"),
    Case("GET", "/api/vocab", params={"q": "secret"}),
    Case("GET", "/api/vocab/stats"),
    Case("GET", "/api/vocab/stats", new_here=True),
    Case("GET", "/api/grammar"),
    Case("GET", "/api/grammar/{point}"),
    Case("GET", "/api/grammar/{point}/{part}/lesson"),
    Case(
        "POST",
        "/api/grammar/{point}/answers",
        json={"exercise": "topic", "word": "水", "answer": "は", "turn": 1},
    ),
    Case("POST", "/api/grammar/{point}/reset", json={"scope": "all"}),
    Case("GET", "/api/profile"),
    Case("GET", "/api/profile", new_here=True),
    Case("PUT", "/api/profile", json=PROFILE),
    Case("PUT", "/api/auth/password", json={"current": PASSWORD, "new": NEW_PASSWORD}),
    Case("POST", "/api/admin/accounts/{user_id}/reset-link", json={"password": PASSWORD}),
]

# Nothing to filter. Those in ONLY_ADD still have to leave the other user alone.
WITHOUT_OWNER_FILTER = {
    ("POST", "/api/anki/note-types"): "only answers to what is sent",
    ("GET", "/api/profile/kana-check"): "draws characters at random",
    ("POST", "/api/profile/kana-check"): "only adds a row, with the owner from the login",
    ("GET", "/api/auth/me"): "finds the login by the secret in the cookie",
    ("GET", "/api/admin/accounts"): "for admins: every account, but nothing about its learning",
    ("GET", "/api/admin/invitations"): "for admins: an invitation belongs to all of them",
    ("POST", "/api/admin/invitations"): "for admins: only adds a row",
    ("DELETE", "/api/admin/invitations/{invitation_id}"): "for admins: an invitation belongs to all of them",
}
ONLY_ADD = [
    Case("POST", "/api/profile/kana-check", json={"answers": [{"char": "あ", "answer": "a"}]}),
    Case("POST", "/api/admin/invitations", json={}),
]

OPEN = {
    ("GET", "/api/health"),
    ("POST", "/api/auth/sign-in"),
    ("POST", "/api/auth/sign-out"),
    ("POST", "/api/auth/join"),
    ("POST", "/api/auth/reset"),
}


def routes() -> Iterator[tuple[str, str]]:
    for context in iter_route_contexts(app.routes):
        assert isinstance(context.original_route, APIRoute), f"{context.path} is not checked for a login"
        for method in context.methods or ():
            yield method, context.path or ""


ROUTES = sorted(set(routes()))


def fill(db, user_id: int, mark: str) -> None:
    """Something in every table with an owner."""
    deck = AnkiMapping(user_id=user_id, **(THEIR_DECK if mark == "secret" else MAPPING))
    db.add(deck)
    db.flush()
    values = {"state": "new", "reps": 0, "lapses": 0, "suspended": False, "interval_days": 0}
    for note in (1, 2):  # the same notes for everyone, as with a shared deck
        db.add(
            Vocab(user_id=user_id, mapping_id=deck.id, anki_note_id=note, word=mark, meaning=mark, **values)
        )
    # One word both could know, and an exercise both have answered.
    values |= {"state": "mature", "word": "本" if mark == "secret" else "水", "meaning": mark}
    db.add(Vocab(user_id=user_id, mapping_id=deck.id, anki_note_id=3, **values))
    learned = {
        "state": 1,
        "step": 1,
        "stability": 1,
        "difficulty": 5,
        "due": utcnow(),
        "last_review": utcnow(),
    }
    for exercise in ("desu/topic", "janai/topic") if mark == "secret" else ("desu/topic",):
        answers = 5 if mark == "secret" else 1
        db.add(GrammarCard(user_id=user_id, exercise=exercise, answers=answers, **learned))
        wrong = {"word": "傘" if exercise == "desu/topic" else "本", "answer": "を", "correct": False}
        right = {"word": "水", "answer": "は", "correct": True}
        db.add(GrammarAnswer(user_id=user_id, exercise=exercise, **(wrong if mark == "secret" else right)))
    # Different marks, so that the point looks different to each of them.
    for part in ("desu/polite", "desu/plain") if mark == "secret" else ("janai/polite",):
        db.add(GrammarMark(user_id=user_id, part=part, exercises=["topic"]))
    db.add(Profile(user_id=user_id, **{**PROFILE, "minutes_per_day": 60 if mark == "secret" else 10}))
    db.add(Assessment(user_id=user_id, skill="hiragana", correct=1, total=9 if mark == "secret" else 2))
    db.add(SyncRun(user_id=user_id, added=0, updated=0, removed=0, skipped=0, total=len(mark)))
    db.add(PasswordReset(user_id=user_id, secret_hash=mark, expires_at=utcnow() + timedelta(days=1)))


def rows_of(new_session, user_id: int) -> dict[str, list[tuple]]:
    with new_session() as db:
        return {
            table.name: sorted(
                map(tuple, db.execute(select(table).where(table.c.user_id == user_id))), key=str
            )
            for table in Base.metadata.sorted_tables
            if "user_id" in table.c
        }


# They differ from run to run, with one user as well as with two.
CHANGING = {"id", "finished_at", "updated_at", "taken_at", "expires_at", "url", "now"}


def comparable(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: comparable(v) for k, v in value.items() if k not in CHANGING}
    if isinstance(value, list):
        return [comparable(v) for v in value]
    return value


@pytest.fixture
def check(browser, new_session, monkeypatch):
    """Runs a case and fails if one user notices or changes anything of the other. `filter_` replaces the
    owner filter, only while the request runs."""

    def run(case: Case, filter_=owner.owned_by) -> None:
        answers = []
        for with_other_user in (False, True):
            with new_session() as db:
                tables = ", ".join(t.name for t in Base.metadata.sorted_tables)
                db.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))
                db.commit()
            me = browser("hana", admin=True)
            my_id = int(me.headers["x-monjin-account"])
            other_id = their_row = 0
            if with_other_user:
                other_id = int(browser("kenji").headers["x-monjin-account"])
            with new_session() as db:
                if not case.new_here:
                    fill(db, my_id, "mine")
                if with_other_user:
                    fill(db, other_id, "secret")
                db.commit()
                if case.theirs:
                    # Without the second user, the id simply doesn't exist: the answers must be the same.
                    owned_by_other = select(case.theirs).filter_by(user_id=other_id)
                    their_row = getattr(db.scalars(owned_by_other).first(), "id", 4711)
                body = case.json(db, other_id if case.theirs else my_id) if callable(case.json) else case.json
            before = rows_of(new_session, other_id)
            url = case.route.format(mapping_id=their_row, user_id=my_id, point="desu", part="polite")
            with monkeypatch.context() as patch:
                patch.setattr(owner, "owned_by", filter_)
                res = me.request(case.method, url, json=body, params=case.params)
            answers.append((res.status_code, comparable(res.json()) if res.content else None))
            assert rows_of(new_session, other_id) == before, "changed the other user's rows"
        assert answers[0] == answers[1], "the answer depends on the other user"
        expected = {case.refused} if case.theirs else {200, 204}
        assert answers[0][0] in expected, answers[0]

    return run


@pytest.mark.parametrize("case", [*CASES, *ONLY_ADD], ids=str)
def test_the_other_user_makes_no_difference(check, case):
    check(case)


@pytest.mark.parametrize("case", CASES, ids=str)
def test_every_case_notices_a_missing_filter(check, case):
    with pytest.raises(AssertionError, match="other user"):
        check(case, lambda *_: true())


# Every dao function that filters by owner. Found by reading them, so a new one is covered too.
FILTERED = [
    function
    for dao in (account_dao, grammar_dao, profile_dao, vocab_dao)
    for function in vars(dao).values()
    if inspect.isfunction(function)
    and function.__module__ == dao.__name__
    and "owned_by(" in inspect.getsource(function)
]


@pytest.mark.parametrize("function", FILTERED, ids=lambda f: f.__name__)
def test_every_single_filter_is_guarded(check, function):
    """Takes the filter away in one place only. Another one on the same path could hide it above."""

    def all_but_one(model, user_id):
        missing = sys._getframe(1).f_code is function.__code__
        return true() if missing else model.user_id == user_id

    noticed = []
    for case in CASES:
        try:
            check(case, all_but_one)
        except AssertionError as e:
            if "other user" in str(e):
                noticed.append(str(case))
                break
    assert noticed, f"No case notices when {function.__name__} forgets the owner"


def test_every_dao_is_searched_for_filters():
    folder = Path(inspect.getfile(owner)).parent
    with_filter = {p.stem for p in folder.glob("*.py") if "owner.owned_by(" in p.read_text()}
    assert with_filter - {"owner"} == {f.__module__.rsplit(".", 1)[1] for f in FILTERED}


def test_every_endpoint_has_a_case_or_a_reason():
    with_case = {(c.method, c.route) for c in CASES}
    assert with_case | set(WITHOUT_OWNER_FILTER) | OPEN == set(ROUTES)
    assert not with_case & set(WITHOUT_OWNER_FILTER)


def test_no_answer_waits_with_a_database_connection(check, engine, monkeypatch):
    """`Route` says what happens otherwise."""
    for context in iter_route_contexts(app.routes):
        route = context.original_route
        if isinstance(route, APIRoute) and "db" in inspect.signature(route.endpoint).parameters:
            assert isinstance(route, Route), f"{context.path}: route_class is missing"
    held = []
    real = fastapi.routing.serialize_response

    async def spy(**values):
        held.append(engine.pool.checkedout())
        return await real(**values)

    monkeypatch.setattr(fastapi.routing, "serialize_response", spy)
    for case in CASES:
        check(case)
    assert len(held) > len(CASES) and set(held) == {0}


def ask(client, method, route):
    return client.request(
        method, route.format(mapping_id=1, invitation_id=1, user_id=1, point="desu", part="polite"), json={}
    )


@pytest.mark.parametrize(("method", "route"), [r for r in ROUTES if r not in OPEN])
def test_nothing_answers_without_a_login(browser, method, route):
    assert ask(browser(), method, route).status_code == 401
    stranger = browser()
    stranger.cookies.set("monjin", "made up")
    stranger.headers["x-monjin-account"] = "1"
    assert ask(stranger, method, route).status_code == 401


@pytest.mark.parametrize(
    ("method", "route"), [r for r in ROUTES if r not in OPEN and r != ("GET", "/api/auth/me")]
)
def test_a_page_of_another_account_is_refused(browser, method, route):
    """`signed_in` says when this happens."""
    hana, kenji = browser("hana", admin=True), browser("kenji")
    hana.headers["x-monjin-account"] = kenji.headers["x-monjin-account"]
    assert ask(hana, method, route).status_code == 412
    del hana.headers["x-monjin-account"]
    assert ask(hana, method, route).status_code == 412


@pytest.mark.parametrize(("method", "route"), ROUTES)
def test_what_only_admins_may_do(browser, method, route):
    refused = ask(browser("kenji"), method, route).status_code == 403
    assert refused == route.startswith("/api/admin/")


# Tables without a required owner, and why.
SHARED = {
    "user_account": "is the owner",
    "invitation": "belongs to all admins together",
}


def test_every_table_has_an_owner_or_a_reason():
    without = set()
    for table in Base.metadata.sorted_tables:
        column = table.c.get("user_id")
        keys = column.foreign_keys if column is not None else ()
        if column is None or column.nullable or "user_account.id" not in {k.target_fullname for k in keys}:
            without.add(table.name)
        elif not any(k.ondelete == "CASCADE" and k.target_fullname == "user_account.id" for k in keys):
            pytest.fail(f"{table.name} stays behind when its owner is deleted")
    assert without == set(SHARED)
    owned = {str(m.local_table) for m in Base.registry.mappers if issubclass(m.class_, Owned)}
    assert owned == {t.name for t in Base.metadata.sorted_tables} - without


def test_the_database_refuses_a_word_in_someone_elses_deck(browser, new_session):
    hana, kenji = (int(browser(n).headers["x-monjin-account"]) for n in ("hana", "kenji"))
    with new_session() as db:
        fill(db, kenji, "secret")
        db.commit()
        [theirs] = db.scalars(select(AnkiMapping.id))
        word = {"word": "水", "meaning": "water", "state": "new", "anki_note_id": 9}
        numbers = {"reps": 0, "lapses": 0, "suspended": False, "interval_days": 0}
        db.add(Vocab(user_id=hana, mapping_id=theirs, **word, **numbers))
        with pytest.raises(Exception, match="fk_vocab_mapping_id_user_id_anki_mapping"):
            db.commit()


def test_an_account_takes_everything_with_it(browser, new_session):
    hana, kenji = (int(browser(n).headers["x-monjin-account"]) for n in ("hana", "kenji"))
    with new_session() as db:
        fill(db, hana, "mine")
        fill(db, kenji, "secret")
        db.commit()
        kept = rows_of(new_session, hana)
        db.execute(text(f"DELETE FROM user_account WHERE id = {kenji}"))
        db.commit()
    assert all(rows_of(new_session, hana).values()) and rows_of(new_session, hana) == kept
    assert not any(rows_of(new_session, kenji).values())
    assert LoginSession.__tablename__ in kept
