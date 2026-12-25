"""Anki setup and sync. Anki owns the vocabulary: a sync makes our copy match it and never writes back."""

from collections import defaultdict
from typing import Any, NamedTuple

from sqlalchemy.orm import Session

from app.anki import text
from app.anki.client import AnkiClient
from app.daos import owner, vocab_dao
from app.exceptions import AnkiError, ConflictError, NotFoundError
from app.models import AnkiMapping, SyncRun, Vocab, VocabState
from app.schemas.anki import AnkiStatus, MappingIn, MappingOut, NoteTypeOut

MATURE_DAYS = 21  # Anki's own limit between young and mature
_ORDER = list(VocabState)


def _lock_words(db: Session, user_id: int) -> None:
    """Before changing decks or words. Ends with the transaction, also when the server crashes."""
    if not owner.lock_words(db, user_id):
        raise ConflictError("A sync is running. Try again when it is done.")


# Common field names, best first. Only a suggestion: the learner confirms it next to a sample card.
_WORD = ("expression", "word", "vocab", "kanji", "japanese", "front")
_READING = ("reading", "kana", "furigana", "hiragana")
_MEANING = ("meaning", "english", "definition", "translation", "german", "back")


def status(client: AnkiClient) -> AnkiStatus:
    try:
        client.version()
    except Exception as e:  # any failure is the answer here
        return AnkiStatus(connected=False, url=client.url, error=str(e))
    return AnkiStatus(connected=True, url=client.url)


def _guess(fields: list[str], names: tuple[str, ...], taken: set[str]) -> str | None:
    free = [f for f in fields if f not in taken]
    for match in (lambda f, n: f.lower() == n, lambda f, n: n in f.lower()):
        for name in names:
            for field in free:
                if match(field, name):
                    taken.add(field)
                    return field
    return None


def note_types(client: AnkiClient, deck: str) -> list[NoteTypeOut]:
    """The note types used in a deck, each with one sample card."""
    out = []
    for name in client.note_types():
        ids = client.find_cards(deck, name)
        if not ids:
            continue
        sample = {}
        if info := client.cards_info(ids[:1]):
            sample = {k: text.plain(v["value"])[:120] for k, v in info[0]["fields"].items()}
        fields = client.fields(name)
        taken: set[str] = set()
        out.append(
            NoteTypeOut(
                name=name,
                cards=len(ids),
                fields=fields,
                sample=sample,
                guess_word=_guess(fields, _WORD, taken),
                guess_reading=_guess(fields, _READING, taken),
                guess_meaning=_guess(fields, _MEANING, taken),
            )
        )
    return sorted(out, key=lambda t: -t.cards)


def save_mapping(db: Session, user_id: int, data: MappingIn) -> AnkiMapping:
    """One mapping per deck and note type: saving it again changes its fields."""
    _lock_words(db, user_id)
    mapping = vocab_dao.mapping_for(db, user_id, data.deck, data.note_type)
    if mapping is None:
        mapping = AnkiMapping(user_id=user_id, **data.model_dump())
        db.add(mapping)
    else:
        for key, value in data.model_dump().items():
            setattr(mapping, key, value)
    db.commit()
    return mapping


def delete_mapping(db: Session, user_id: int, mapping_id: int) -> None:
    _lock_words(db, user_id)
    mapping = vocab_dao.mapping(db, user_id, mapping_id)
    if mapping is None:
        raise NotFoundError("This deck is not set up.")
    db.delete(mapping)
    db.commit()


def card_state(card: dict[str, Any]) -> VocabState:
    # Anki's card types: 0 new, 1 learning, 2 review, 3 relearning.
    match card["type"]:
        case 0:
            return VocabState.NEW
        case 2:
            return VocabState.MATURE if card["interval"] >= MATURE_DAYS else VocabState.YOUNG
        case _:
            return VocabState.LEARNING


def _vocab_values(mapping: MappingOut, cards: list[dict[str, Any]]) -> dict[str, Any] | None:
    """One note from its cards, or None without a word. The best card counts: knowing 食べる in one
    direction is enough to read it."""
    fields = cards[0]["fields"]
    wanted = [mapping.word_field, mapping.meaning_field, *filter(None, [mapping.reading_field])]
    if missing := [f for f in wanted if f not in fields]:
        raise AnkiError(
            f"The note type '{mapping.note_type}' has no field '{missing[0]}' now. Press Change fields."
        )
    raw_word = fields[mapping.word_field]["value"]
    word = text.word(raw_word)
    if not word:
        return None
    reading = text.reading(raw_word)
    if mapping.reading_field:
        raw = fields[mapping.reading_field]["value"]
        reading = text.reading(raw) or text.plain(raw) or reading
    return {
        "mapping_id": mapping.id,
        "word": word,
        "reading": reading,
        "meaning": text.plain(fields[mapping.meaning_field]["value"]),
        "state": max((card_state(c) for c in cards), key=_ORDER.index).value,
        # Anki stores a learning step under a day as negative seconds.
        "interval_days": max(0, *(c["interval"] for c in cards)),
        "reps": sum(c["reps"] for c in cards),
        "lapses": sum(c["lapses"] for c in cards),
        "suspended": all(c["queue"] == -1 for c in cards),
    }


class Found(NamedTuple):
    """What Anki has for some decks: the values of each note, and how many notes have no word."""

    notes: dict[int, dict[str, Any]]
    skipped: int


def _decks(db: Session, user_id: int) -> list[MappingOut]:
    return [MappingOut.model_validate(m) for m in vocab_dao.mappings(db, user_id)]


def _last_sync(db: Session, user_id: int) -> int | None:
    last = vocab_dao.last_sync(db, user_id)
    return last.id if last else None


def sync(db: Session, user_id: int, client: AnkiClient) -> SyncRun:
    decks, last = _decks(db, user_id), _last_sync(db, user_id)
    if not decks:
        raise ConflictError("Set up a deck first.")
    # Reading can take minutes. Without this, it would keep a database connection from everyone else.
    db.rollback()
    return store(db, user_id, decks, last, read(client, decks))


def read(client: AnkiClient, decks: list[MappingOut]) -> Found:
    """Everything from Anki before a row changes, so a sync that breaks off changes nothing."""
    notes: dict[int, dict[str, Any]] = {}
    skipped = 0
    for mapping in decks:
        cards = client.cards_info(client.find_cards(mapping.deck, mapping.note_type))
        if not cards:
            # A renamed deck looks like an empty one. Never answer that by deleting the vocabulary.
            raise AnkiError(
                f"Anki has no '{mapping.note_type}' cards in '{mapping.deck}'. "
                "Was the deck renamed? Nothing was changed."
            )
        by_note = defaultdict(list)
        for card in cards:
            by_note[card["note"]].append(card)
        found = {note_id: _vocab_values(mapping, note_cards) for note_id, note_cards in by_note.items()}
        if not any(found.values()):
            # The wrong field is set up. Going on would delete every word of this deck.
            raise AnkiError(
                f"The field '{mapping.word_field}' is empty on every card in '{mapping.deck}'. "
                "Press Change fields and choose another one for the word. Nothing was changed."
            )
        for note_id, values in found.items():
            if note_id in notes:  # a deck and its subdeck are both set up: the first one counts
                continue
            if values is None:
                skipped += 1
            else:
                notes[note_id] = values
    return Found(notes, skipped)


def store(db: Session, user_id: int, decks: list[MappingOut], last_sync: int | None, found: Found) -> SyncRun:
    """Make one user's words match what was read for `decks` when `last_sync` was the newest one."""
    _lock_words(db, user_id)
    if _decks(db, user_id) != decks:
        raise ConflictError("Your decks were changed during the sync. No word was changed. Sync again.")
    if _last_sync(db, user_id) != last_sync:
        # What was read may be older than what that sync has stored.
        raise ConflictError("Another sync finished in the meantime. No word was changed. Sync again.")
    existing = vocab_dao.by_note_id(db, user_id)
    added = updated = 0
    for note_id, values in found.notes.items():
        row = existing.pop(note_id, None)
        if row is None:
            db.add(Vocab(user_id=user_id, anki_note_id=note_id, **values))
            added += 1
        elif any(getattr(row, k) != v for k, v in values.items()):
            for k, v in values.items():
                setattr(row, k, v)
            updated += 1
    for row in existing.values():
        db.delete(row)
    run = SyncRun(
        user_id=user_id,
        added=added,
        updated=updated,
        removed=len(existing),
        skipped=found.skipped,
        total=len(found.notes),
    )
    db.add(run)
    db.commit()
    return run
