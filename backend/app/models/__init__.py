"""All models, so Alembic sees every table."""

from app.models.account import Invitation, LoginSession, Owned, PasswordReset, UserAccount
from app.models.anki import AnkiMapping, SyncRun, Vocab, VocabState
from app.models.grammar import GrammarAnswer, GrammarCard, GrammarMark
from app.models.profile import Assessment, Profile

__all__ = [
    "AnkiMapping",
    "Assessment",
    "GrammarAnswer",
    "GrammarCard",
    "GrammarMark",
    "Invitation",
    "LoginSession",
    "Owned",
    "PasswordReset",
    "Profile",
    "SyncRun",
    "UserAccount",
    "Vocab",
    "VocabState",
]
