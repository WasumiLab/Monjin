import re
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

import pytest
from argon2 import PasswordHasher
from sqlalchemy import select, text, update

from app import account_links
from app.core import security
from app.core.config import REPO_ROOT, settings
from app.core.time import utcnow
from app.exceptions import BusyError
from app.models import Invitation, LoginSession, PasswordReset, UserAccount
from app.schemas.account import NAME, JoinIn
from app.schemas.anki import FIELD_MAX, SYNC_MAX_BYTES
from app.services import account_service
from tests.conftest import PASSWORD

NEW = "eight green frogs"


def sign_in(browser, name="hana", password=PASSWORD, **more):
    """As the website does it: the page then names the account in every request."""
    res = browser.post("/api/auth/sign-in", json={"name": name, "password": password, **more})
    if res.status_code == 200:
        browser.headers["x-monjin-account"] = str(res.json()["id"])
    return res


def secret_of(link):
    assert link.status_code == 200, link.text
    return link.json()["url"].split("#")[1]


def works(browser):
    return browser.get("/api/auth/me").status_code == 200


def move(new_session, model, **ago):
    """As if a row had been written earlier: every time in it lies further back."""
    by = timedelta(**ago)
    times = ("created_at", "last_seen_at", "expires_at")
    with new_session() as db:
        db.execute(update(model).values({t: getattr(model, t) - by for t in times if hasattr(model, t)}))
        db.commit()


def test_the_website_knows_the_same_limits():
    """types.ts repeats them, so that the page can keep to them before it sends anything."""
    source = (REPO_ROOT / "frontend/src/lib/types.ts").read_text(encoding="utf-8")
    website = {name: int(value) for name, value in re.findall(r"export const (\w+) = ([\d_]+);", source)}
    password = JoinIn.model_json_schema()["properties"]["password"]
    shortest, longest = re.findall(r"\d+", NAME.split("]")[1])
    assert str(UserAccount.__table__.c.name.type) == f"VARCHAR({longest})"
    assert website == {
        "PASSWORD_MIN": password["minLength"],
        "PASSWORD_MAX": password["maxLength"],
        "NAME_MIN": int(shortest),
        "NAME_MAX": int(longest),
        "STAYS_FOR_DAYS": account_service.STAYS_FOR.days,
        "SYNC_MAX_BYTES": SYNC_MAX_BYTES,
        "FIELD_MAX": FIELD_MAX,
    }


def test_the_demo_keeps_the_login_of_the_real_website(client, browser, monkeypatch):
    page = browser()
    sign_in(page)
    monkeypatch.setattr(settings, "db_name", "monjin_demo")
    sign_in(page)
    assert set(page.cookies) == {"monjin", "monjin_demo"}


def test_sign_in_and_out(client, browser):
    page = browser()
    account = sign_in(page, " Hana ").json()
    assert account == page.get("/api/auth/me").json()
    assert (account["name"], account["is_admin"]) == ("hana", True)
    secret = page.cookies["monjin"]
    assert page.post("/api/auth/sign-out", json={"login": account["login"]}).status_code == 204
    assert "monjin" not in page.cookies
    page.cookies.set("monjin", secret)
    assert not works(page)
    assert works(client)  # the other browser of the same person


@pytest.mark.parametrize(
    ("stay", "https", "expected"),
    [
        (False, False, {"HttpOnly", "Path=/", "SameSite=strict"}),
        (True, False, {"HttpOnly", "Path=/", "SameSite=strict", "Max-Age=2592000"}),
        (False, True, {"HttpOnly", "Path=/", "SameSite=strict", "Secure"}),
    ],
)
def test_the_cookie(client, browser, monkeypatch, stay, https, expected):
    if https:
        monkeypatch.setattr(settings, "public_url", "https://monjin.example.com")
    cookie = sign_in(browser(), stay=stay).headers["set-cookie"]
    value, *flags = cookie.split("; ")
    assert set(flags) == expected
    assert value.startswith("__Host-monjin=" if https else "monjin=")


def test_the_database_holds_no_secret(client, browser, new_session):
    page = browser()
    sign_in(page)
    invitation = secret_of(client.post("/api/admin/invitations", json={}))
    reset = secret_of(client.post("/api/admin/accounts/1/reset-link", json={"password": PASSWORD}))
    with new_session() as db:
        stored = [
            str(row)
            for table in ("user_account", "login_session", "invitation", "password_reset")
            for row in db.execute(text(f"SELECT * FROM {table}"))
        ]
    for secret in (PASSWORD, page.cookies["monjin"], invitation, reset):
        assert not any(secret in row for row in stored)


def test_a_wrong_password_and_an_unknown_name_look_the_same(client, browser, monkeypatch):
    checked = []
    real = security._hasher

    class Spy:
        def verify(self, *args):
            checked.append(args)
            return real.verify(*args)

    monkeypatch.setattr(security, "_hasher", Spy())
    answers = [
        sign_in(browser(), *who)
        for who in (("hana", "wrong"), ("nobody", "wrong"), ("nobody", "nobody"), ("ha\0na\0", "x"))
    ]
    assert {(a.status_code, a.text) for a in answers} == {(400, answers[0].text)}
    assert len(checked) == 4


def test_the_same_password_from_another_keyboard(browser):
    hashed = security.hash_password("gr\u00fcne Fr\u00f6sche")
    assert security.verify_password("gru\u0308ne Fro\u0308sche", hashed)


def test_a_weaker_hash_is_replaced_at_the_next_sign_in(client, browser, new_session, monkeypatch):
    def stored():
        with new_session() as db:
            return db.scalar(select(UserAccount.password_hash))

    before = stored()
    monkeypatch.setattr(security, "_hasher", PasswordHasher(time_cost=2, memory_cost=8, parallelism=1))
    assert sign_in(browser()).status_code == 200
    assert stored() != before and "t=2" in stored()
    assert sign_in(browser()).status_code == 200


def test_only_a_few_passwords_are_checked_at_once(monkeypatch):
    monkeypatch.setattr(security, "WAIT_SECONDS", 0.01)
    monkeypatch.setattr(security, "_checks", threading.BoundedSemaphore(1))
    with security._checks, pytest.raises(BusyError):
        security.verify_password("x", None)
    assert not security.verify_password("x", None)  # the turn was given back


# ── How long a login lasts ──


def test_a_login_that_stays_lasts_as_long_as_there_are_visits(client, browser, new_session):
    page = browser()
    sign_in(page, stay=True)
    for _ in range(3):
        move(new_session, LoginSession, days=29)
        res = page.get("/api/profile")
        assert res.status_code == 200 and "Max-Age=2592000" in res.headers["set-cookie"]
        assert "set-cookie" not in page.get("/api/profile").headers  # not on every request
    move(new_session, LoginSession, days=30, minutes=1)
    assert not works(page)


def test_a_login_that_doesnt_stay_ends_after_a_day(client, browser, new_session):
    page = browser()
    sign_in(page)
    move(new_session, LoginSession, hours=23)
    assert works(page)
    move(new_session, LoginSession, hours=2)
    assert not works(page)


def test_the_value_of_the_cookie_never_changes(client, browser, new_session):
    """With a new one, two tabs could overtake each other, and the slower one would be signed out."""
    page = browser()
    sign_in(page, stay=True)
    before = page.cookies["monjin"]
    move(new_session, LoginSession, days=2)
    page.get("/api/profile")
    assert page.cookies["monjin"] == before


def test_old_logins_are_forgotten(client, browser, new_session):
    move(new_session, LoginSession, days=2)
    sign_in(browser())
    with new_session() as db:
        assert len(db.scalars(select(LoginSession)).all()) == 1


# ── Several tabs ──


def test_signing_in_with_another_account_replaces_the_login(client, browser):
    browser("kenji")
    page = browser()
    first = sign_in(page).json()
    old_secret = page.cookies["monjin"]
    assert sign_in(page, "kenji").status_code == 200
    page.headers["x-monjin-account"] = str(first["id"])  # the first tab
    assert page.get("/api/profile").status_code == 412
    page.cookies.set("monjin", old_secret)
    assert not works(page)


def test_a_late_sign_out_doesnt_end_a_newer_login(client, browser):
    page = browser()
    old = sign_in(page).json()["login"]
    sign_in(page)
    assert page.post("/api/auth/sign-out", json={"login": old}).status_code == 204
    assert works(page)


def test_signing_out_twice_or_without_a_login(client, browser):
    page = browser()
    assert page.post("/api/auth/sign-out", json={}).status_code == 204
    sign_in(page)
    assert page.post("/api/auth/sign-out", json={}).status_code == 204
    assert not works(page)


# ── Invitations ──


def join(browser, secret, name="kenji", password=NEW):
    page = browser()
    return page, page.post("/api/auth/join", json={"secret": secret, "name": name, "password": password})


def test_an_invitation_works_once(client, browser):
    secret = secret_of(client.post("/api/admin/invitations", json={}))
    assert len(client.get("/api/admin/invitations").json()) == 1
    page, joined = join(browser, secret, "Kenji")
    assert (joined.json()["name"], joined.json()["is_admin"]) == ("kenji", False)
    assert works(page)
    assert join(browser, secret, "aiko")[1].status_code == 400
    assert client.get("/api/admin/invitations").json() == []
    assert [a["name"] for a in client.get("/api/admin/accounts").json()] == ["hana", "kenji"]


def test_two_people_with_one_link(client, browser):
    secret = secret_of(client.post("/api/admin/invitations", json={}))
    with ThreadPoolExecutor(8) as pool:
        results = list(pool.map(lambda i: join(browser, secret, f"user{i}")[1].status_code, range(8)))
    assert sorted(results) == [200] + [400] * 7


@pytest.mark.parametrize("name", ["hana", "HANA", "h", "with space", "ünï", "a" * 33, "na\0me"])
def test_a_name_that_cant_be_used_leaves_the_link_working(client, browser, name):
    secret = secret_of(client.post("/api/admin/invitations", json={}))
    assert join(browser, secret, name)[1].status_code in (409, 422)
    assert join(browser, secret, password="short")[1].status_code == 422
    assert join(browser, secret)[1].status_code == 200


def test_an_invitation_that_is_old_or_taken_back(client, browser, new_session):
    old = secret_of(client.post("/api/admin/invitations", json={}))
    move(new_session, Invitation, days=8)
    assert join(browser, old)[1].status_code == 400
    revoked = secret_of(client.post("/api/admin/invitations", json={}))
    [listed] = client.get("/api/admin/invitations").json()
    assert client.delete(f"/api/admin/invitations/{listed['id']}").status_code == 204
    assert client.delete(f"/api/admin/invitations/{listed['id']}").status_code == 404
    assert join(browser, revoked)[1].status_code == 400


def test_a_wrong_name_is_explained_in_plain_words(client, browser):
    secret = secret_of(client.post("/api/admin/invitations", json={}))
    [refused] = join(browser, secret, "with space")[1].json()["detail"]
    assert refused["msg"].startswith("A name has 2 to 32 characters")


@pytest.mark.parametrize("path", ["join", "reset"])
def test_a_made_up_link_costs_no_password_check(client, browser, monkeypatch, path):
    monkeypatch.setattr(security, "hash_password", lambda _: pytest.fail("hashed"))
    body = {"secret": "made up", "name": "kenji", "password": NEW}
    assert browser().post(f"/api/auth/{path}", json=body).status_code == 400


# ── Passwords ──


@pytest.mark.parametrize("password", [None, "wrong"])
def test_the_password_is_asked_again(client, password):
    refused = [
        client.post("/api/admin/invitations", json={"makes_admin": True, "password": password}),
        client.post("/api/admin/accounts/1/reset-link", json={"password": password or ""}),
        client.put("/api/auth/password", json={"current": password or "", "new": NEW}),
    ]
    assert [r.status_code for r in refused] == [403, 403, 403]
    assert client.get("/api/admin/invitations").json() == []


def test_an_invitation_for_an_admin(client, browser):
    link = client.post("/api/admin/invitations", json={"makes_admin": True, "password": PASSWORD})
    page, joined = join(browser, secret_of(link))
    assert joined.json()["is_admin"]


def test_a_new_password_ends_the_other_logins(client, browser):
    here, there = browser(), browser()
    sign_in(here)
    sign_in(there)
    link = secret_of(client.post("/api/admin/accounts/1/reset-link", json={"password": PASSWORD}))
    assert here.put("/api/auth/password", json={"current": PASSWORD, "new": NEW}).status_code == 204
    assert works(here) and not works(there) and not works(client)
    assert sign_in(browser()).status_code == 400
    assert sign_in(browser(), password=NEW).status_code == 200
    # Whoever knew an open link would otherwise still get in.
    assert browser().post("/api/auth/reset", json={"secret": link, "password": NEW}).status_code == 400


def test_a_copied_cookie_ends_with_the_old_password(client, browser):
    page, copy = browser(), browser()
    sign_in(page, stay=True)
    copy.cookies.set("monjin", page.cookies["monjin"])
    assert works(copy)
    res = page.put("/api/auth/password", json={"current": PASSWORD, "new": NEW})
    assert "Max-Age=2592000" in res.headers["set-cookie"]
    assert works(page) and not works(copy)


def test_two_changes_of_the_password_at_once(client, monkeypatch, new_session):
    real = security.hash_password

    def slow(password):
        with new_session() as db:
            db.execute(update(UserAccount).values(password_hash=real("someone was faster")))
            db.commit()
        return real(password)

    monkeypatch.setattr(security, "hash_password", slow)
    res = client.put("/api/auth/password", json={"current": PASSWORD, "new": NEW})
    assert res.status_code == 409


def test_two_reset_links_made_at_the_same_moment(client, browser, new_session):
    """By two admins, or an admin and the terminal."""
    first = secret_of(client.post("/api/admin/accounts/1/reset-link", json={"password": PASSWORD}))
    second = security.new_secret()
    with new_session() as db:
        until = utcnow() + account_service.RESET_LASTS
        db.add(PasswordReset(user_id=1, secret_hash=security.hash_secret(second), expires_at=until))
        db.commit()
    worked = [
        browser().post("/api/auth/reset", json={"secret": s, "password": NEW}).status_code
        for s in (first, second)
    ]
    assert worked == [204, 400]


def test_a_reset_link_works_once_and_ends_every_login(client, browser, new_session):
    kenji = browser("kenji")
    path, body = "/api/admin/accounts/2/reset-link", {"password": PASSWORD}
    first, second = (secret_of(client.post(path, json=body)) for _ in range(2))
    reset = [
        browser().post("/api/auth/reset", json={"secret": s, "password": NEW}).status_code
        for s in (first, second, second)
    ]
    assert reset == [400, 204, 400]
    assert not works(kenji) and works(client)
    assert sign_in(browser(), "kenji", NEW).status_code == 200
    old = secret_of(client.post(path, json=body))
    move(new_session, PasswordReset, hours=25)
    assert browser().post("/api/auth/reset", json={"secret": old, "password": NEW}).status_code == 400
    assert client.post("/api/admin/accounts/99/reset-link", json=body).status_code == 404


def test_a_password_changed_during_the_sign_in(client, browser, monkeypatch, new_session):
    """The old password was right when it was checked. The new one has already ended all logins."""
    real = security.verify_password

    def slow(password, known):
        right = real(password, known)
        with new_session() as db:
            db.execute(update(UserAccount).values(password_hash=security.hash_password(NEW)))
            db.commit()
        return right

    monkeypatch.setattr(security, "verify_password", slow)
    assert sign_in(browser()).status_code == 400


# ── In the terminal ──


@pytest.fixture
def terminal(new_session, monkeypatch, capsys):
    monkeypatch.setattr(account_links, "session_maker", new_session)

    def run(*args):
        account_links.main(list(args))
        return capsys.readouterr().out

    return run


def test_the_first_account(browser, terminal):
    first, second = (terminal().split("#")[1].strip() for _ in range(2))
    assert join(browser, first)[1].status_code == 400  # only the newest one works
    page, joined = join(browser, second)
    assert joined.json()["is_admin"]
    assert terminal() == ""


def test_the_last_admin_forgot_the_password(client, browser, terminal):
    secret = terminal("Hana").split("#")[1].strip()
    assert browser().post("/api/auth/reset", json={"secret": secret, "password": NEW}).status_code == 204
    assert sign_in(browser(), password=NEW).status_code == 200
    with pytest.raises(SystemExit, match="no account"):
        terminal("nobody")


def test_answers_are_never_stored_by_the_browser(client):
    assert client.get("/api/profile").headers["cache-control"] == "no-store"
