from datetime import datetime

from sqlalchemy import ColumnElement, and_, delete, select, update
from sqlalchemy.orm import Session, contains_eager

from app.daos import owner
from app.models import Invitation, LoginSession, PasswordReset, UserAccount

# ── Accounts ──


def any_account(db: Session) -> bool:
    return db.scalar(select(UserAccount.id).limit(1)) is not None


def accounts(db: Session) -> list[UserAccount]:
    return list(db.scalars(select(UserAccount).order_by(UserAccount.name)))


def account(db: Session, user_id: int) -> UserAccount | None:
    return db.get(UserAccount, user_id)


def by_name(db: Session, name: str) -> UserAccount | None:
    return db.scalars(select(UserAccount).filter_by(name=name)).first()


def set_password(db: Session, user_id: int, new_hash: str, old_hash: str | None = None) -> bool:
    """With `old_hash`, only if that is still the password. Two changes at once can't both win."""
    change = update(UserAccount).where(UserAccount.id == user_id).values(password_hash=new_hash)
    if old_hash is not None:
        change = change.where(UserAccount.password_hash == old_hash)
    return db.scalar(change.returning(UserAccount.id)) is not None


def lock_password(db: Session, user_id: int, password_hash: str) -> bool:
    """Until the end of the transaction the password stays as it is. False if it has changed."""
    unchanged = select(UserAccount.id).filter_by(id=user_id, password_hash=password_hash)
    return db.scalar(unchanged.with_for_update(read=True)) is not None


# ── Logins ──


def login(db: Session, secret_hash: str, now: datetime) -> LoginSession | None:
    return db.scalars(
        select(LoginSession)
        .join(LoginSession.user)
        .options(contains_eager(LoginSession.user))
        .where(LoginSession.secret_hash == secret_hash, LoginSession.expires_at > now)
    ).first()


def extend_login(db: Session, login_id: int, now: datetime, expires_at: datetime) -> None:
    db.execute(
        update(LoginSession)
        .where(LoginSession.id == login_id)
        .values(last_seen_at=now, expires_at=expires_at)
    )


def end_login(db: Session, secret_hash: str, login_id: int | None = None) -> None:
    """With `login_id`, only if the secret belongs to that login."""
    ended = delete(LoginSession).where(LoginSession.secret_hash == secret_hash)
    if login_id is not None:
        ended = ended.where(LoginSession.id == login_id)
    db.execute(ended)


def change_secret(db: Session, login_id: int, secret_hash: str) -> None:
    db.execute(update(LoginSession).where(LoginSession.id == login_id).values(secret_hash=secret_hash))


def end_logins(db: Session, user_id: int, keep: int | None = None) -> None:
    ended = delete(LoginSession).where(owner.owned_by(LoginSession, user_id))
    if keep is not None:
        ended = ended.where(LoginSession.id != keep)
    db.execute(ended)


def forget_expired_logins(db: Session, now: datetime) -> None:
    db.execute(delete(LoginSession).where(LoginSession.expires_at <= now))


# ── Links ──


def _works(link: type[Invitation | PasswordReset], secret_hash: str, now: datetime) -> ColumnElement[bool]:
    return and_(link.secret_hash == secret_hash, link.used_at.is_(None), link.expires_at > now)


def link_works(db: Session, link: type[Invitation | PasswordReset], secret_hash: str, now: datetime) -> bool:
    return db.scalar(select(link.id).where(_works(link, secret_hash, now))) is not None


def open_invitations(db: Session, now: datetime) -> list[Invitation]:
    return list(
        db.scalars(
            select(Invitation)
            .where(Invitation.used_at.is_(None), Invitation.expires_at > now)
            .order_by(Invitation.id)
        )
    )


def use_invitation(db: Session, secret_hash: str, now: datetime) -> bool | None:
    """Whether it makes an admin, or None if it can't be used. One statement, so only one person gets it."""
    return db.scalar(
        update(Invitation)
        .where(_works(Invitation, secret_hash, now))
        .values(used_at=now)
        .returning(Invitation.makes_admin)
    )


def revoke_invitation(db: Session, invitation_id: int) -> bool:
    revoked = delete(Invitation).where(Invitation.id == invitation_id, Invitation.used_at.is_(None))
    return db.scalar(revoked.returning(Invitation.id)) is not None


def forget_first_links(db: Session) -> None:
    db.execute(delete(Invitation).where(Invitation.created_by.is_(None), Invitation.used_at.is_(None)))


def use_reset(db: Session, secret_hash: str, now: datetime) -> int | None:
    """Whose password it sets, or None if it can't be used. One statement, as for an invitation."""
    return db.scalar(
        update(PasswordReset)
        .where(_works(PasswordReset, secret_hash, now))
        .values(used_at=now)
        .returning(PasswordReset.user_id)
    )


def forget_resets(db: Session, user_id: int) -> None:
    db.execute(
        delete(PasswordReset).where(owner.owned_by(PasswordReset, user_id), PasswordReset.used_at.is_(None))
    )
