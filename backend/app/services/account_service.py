"""Accounts, logins and the links that create them."""

from datetime import timedelta

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core import security
from app.core.config import settings
from app.core.time import utcnow
from app.daos import account_dao
from app.exceptions import ConflictError, MonjinError, NotAllowedError, NotFoundError
from app.models import Invitation, LoginSession, PasswordReset, UserAccount
from app.schemas.account import InvitationIn, JoinIn, LinkOut, PasswordIn, ResetIn, SignInIn

STAYS_FOR = timedelta(days=30)  # without a visit
VISIT_LASTS = timedelta(days=1)
# Not on every request: each would write a row.
EXTEND_EVERY = timedelta(hours=1)
INVITATION_LASTS = timedelta(days=7)
RESET_LASTS = timedelta(hours=24)

_DEAD_LINK = "This link doesn't work any more. It was used, taken back or is too old. Ask for a new one."


def current_login(db: Session, secret: str) -> tuple[LoginSession | None, bool]:
    """The login behind a cookie, and whether it was extended, so that the cookie has to follow."""
    now = utcnow()
    login = account_dao.login(db, security.hash_secret(secret), now)
    # Gives the connection back: what follows may take long without needing the database.
    db.commit()
    if login is None or not login.stays or now - login.last_seen_at < EXTEND_EVERY:
        return login, False
    account_dao.extend_login(db, login.id, now, now + STAYS_FOR)
    db.commit()
    return login, True


def _open_login(db: Session, user: UserAccount, stay: bool, replaces: str | None) -> tuple[LoginSession, str]:
    """`replaces` is the cookie the browser had. Its login would otherwise go on without anyone using it."""
    now = utcnow()
    account_dao.forget_expired_logins(db, now)
    if replaces:
        account_dao.end_login(db, security.hash_secret(replaces))
    secret = security.new_secret()
    login = LoginSession(
        secret_hash=security.hash_secret(secret),
        user=user,
        stays=stay,
        expires_at=now + (STAYS_FOR if stay else VISIT_LASTS),
    )
    db.add(login)
    db.commit()
    return login, secret


def sign_in(db: Session, data: SignInIn, replaces: str | None) -> tuple[LoginSession, str]:
    wrong = MonjinError("The name or the password is wrong.")
    # PostgreSQL refuses a text with a NUL character.
    user = account_dao.by_name(db, data.name.replace("\0", ""))
    known = user.password_hash if user else None
    db.commit()  # Gives the connection back while the password is checked.
    right = security.verify_password(data.password, known)
    # The password may have been changed during the check, and that ended all logins but not this one.
    if not right or user is None or known is None or not account_dao.lock_password(db, user.id, known):
        raise wrong
    if security.needs_rehash(known):
        account_dao.set_password(db, user.id, security.hash_password(data.password))
    return _open_login(db, user, data.stay, replaces)


def sign_out(db: Session, secret: str, login_id: int | None) -> bool:
    """False if the cookie belongs to another, newer login. A sign-out that comes late must not end that."""
    secret_hash = security.hash_secret(secret)
    account_dao.end_login(db, secret_hash, login_id)
    db.commit()
    return account_dao.login(db, secret_hash, utcnow()) is None


def confirm(user: UserAccount, password: str | None) -> None:
    """Asks for the password again. Someone who only got into an open page can't go further."""
    if password is None or not security.verify_password(password, user.password_hash):
        raise NotAllowedError("The password is wrong.")


def _hash_for_link(db: Session, link: type[Invitation | PasswordReset], secret: str, password: str) -> str:
    """Looks at the link first. Anyone could otherwise keep the server busy with made-up ones."""
    works = account_dao.link_works(db, link, security.hash_secret(secret), utcnow())
    db.commit()  # Gives the connection back during the expensive part.
    if not works:
        raise MonjinError(_DEAD_LINK)
    return security.hash_password(password)


def join(db: Session, data: JoinIn, replaces: str | None) -> tuple[LoginSession, str]:
    password_hash = _hash_for_link(db, Invitation, data.secret, data.password)
    makes_admin = account_dao.use_invitation(db, security.hash_secret(data.secret), utcnow())
    if makes_admin is None:
        raise MonjinError(_DEAD_LINK)
    user = UserAccount(name=data.name, password_hash=password_hash, is_admin=makes_admin)
    db.add(user)
    try:
        db.flush()
    except IntegrityError as e:
        db.rollback()  # The invitation is unused again.
        raise ConflictError("This name is taken. Choose another one.") from e
    return _open_login(db, user, data.stay, replaces)


def reset_password(db: Session, data: ResetIn) -> None:
    password_hash = _hash_for_link(db, PasswordReset, data.secret, data.password)
    user_id = account_dao.use_reset(db, security.hash_secret(data.secret), utcnow())
    if user_id is None:
        raise MonjinError(_DEAD_LINK)
    account_dao.set_password(db, user_id, password_hash)
    account_dao.end_logins(db, user_id)
    account_dao.forget_resets(db, user_id)
    db.commit()


def change_password(db: Session, login: LoginSession, data: PasswordIn) -> str:
    """Returns a new secret for the cookie. A copy of the old one would otherwise stay signed in."""
    user, old_hash = login.user, login.user.password_hash
    confirm(user, data.current)
    if not account_dao.set_password(db, user.id, security.hash_password(data.new), old_hash):
        raise ConflictError("The password was changed somewhere else just now. Sign in again.")
    account_dao.end_logins(db, user.id, keep=login.id)
    account_dao.forget_resets(db, user.id)
    secret = security.new_secret()
    account_dao.change_secret(db, login.id, security.hash_secret(secret))
    db.commit()
    return secret


def _link(page: str, secret: str) -> str:
    """The secret stands after #, which a browser never sends, so it is in no server's log."""
    return f"{settings.address}/{page}#{secret}"


def _invite(db: Session, created_by: int | None, makes_admin: bool) -> LinkOut:
    secret = security.new_secret()
    invitation = Invitation(
        secret_hash=security.hash_secret(secret),
        created_by=created_by,
        makes_admin=makes_admin,
        expires_at=utcnow() + INVITATION_LASTS,
    )
    db.add(invitation)
    db.commit()
    return LinkOut(id=invitation.id, url=_link("join", secret), expires_at=invitation.expires_at)


def invite(db: Session, user: UserAccount, data: InvitationIn) -> LinkOut:
    if data.makes_admin:
        confirm(user, data.password)
    return _invite(db, user.id, data.makes_admin)


def invite_first(db: Session) -> LinkOut | None:
    """For the person who sets up Monjin. None as soon as there is an account."""
    if account_dao.any_account(db):
        return None
    account_dao.forget_first_links(db)
    return _invite(db, None, makes_admin=True)


def revoke_invitation(db: Session, invitation_id: int) -> None:
    if not account_dao.revoke_invitation(db, invitation_id):
        raise NotFoundError("This invitation was used or taken back.")
    db.commit()


def reset_link(db: Session, user: UserAccount) -> LinkOut:
    """Replaces an earlier one. Two made at the same moment can both be open, but using one ends the other."""
    account_dao.forget_resets(db, user.id)
    secret = security.new_secret()
    reset = PasswordReset(
        secret_hash=security.hash_secret(secret), user_id=user.id, expires_at=utcnow() + RESET_LASTS
    )
    db.add(reset)
    db.commit()
    return LinkOut(id=reset.id, url=_link("reset", secret), expires_at=reset.expires_at)


def reset_link_for(db: Session, admin: UserAccount, user_id: int, password: str) -> LinkOut:
    confirm(admin, password)
    user = account_dao.account(db, user_id)
    if user is None:
        raise NotFoundError("There is no such account.")
    return reset_link(db, user)
