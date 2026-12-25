"""Passwords, and the random values in cookies and links. The password part follows phsar (NOTICE.md)."""

import hashlib
import secrets
import threading
import unicodedata

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from app.exceptions import BusyError

# Argon2id with the library's defaults. With other ones, the next sign-in rewrites an older hash.
_hasher = PasswordHasher()

# A check takes a lot of memory on purpose. Without a limit, many sign-ins at once would use up the server's.
_checks = threading.BoundedSemaphore(4)
WAIT_SECONDS = 5


def _typed(password: str) -> str:
    """The same password from every keyboard: a Mac can send ü as u with a mark."""
    return unicodedata.normalize("NFKC", password)


def _wait_for_turn() -> None:
    if not _checks.acquire(timeout=WAIT_SECONDS):
        raise BusyError("Too many people are signing in right now. Try again in a moment.")


def hash_password(password: str) -> str:
    _wait_for_turn()
    try:
        return _hasher.hash(_typed(password))
    finally:
        _checks.release()


# What an unknown name is checked against, so that its answer takes as long as a wrong password.
_nobody = _hasher.hash(secrets.token_urlsafe())


def verify_password(password: str, password_hash: str | None) -> bool:
    _wait_for_turn()
    try:
        return _hasher.verify(password_hash or _nobody, _typed(password)) and password_hash is not None
    except (VerificationError, InvalidHashError):
        return False
    finally:
        _checks.release()


def needs_rehash(password_hash: str) -> bool:
    return _hasher.check_needs_rehash(password_hash)


def new_secret() -> str:
    return secrets.token_urlsafe(32)


def hash_secret(secret: str) -> str:
    """Fast, unlike for passwords: nobody can guess 32 random bytes."""
    return hashlib.sha256(secret.encode()).hexdigest()
