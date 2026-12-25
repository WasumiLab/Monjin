"""Anki setup and sync. Anki owns the vocabulary: a sync makes our copy match it.

frontend/src/lib/anki.ts reads the cards. What it sends is checked and turned into words here."""

from typing import Any, NamedTuple

from sqlalchemy.orm import Session

from app.anki import text
from app.daos import owner, vocab_dao
from app.exceptions import AnkiError, ConflictError, NotFoundError, TooLargeError
from app.models import AnkiMapping, SyncRun, Vocab, VocabState
from app.schemas.anki import (
    NOTES_MAX,
    CardIn,
    DeckIn,
    MappingIn,
    MappingOut,
    NoteIn,
    NoteTypeIn,
    NoteTypeOut,
    SyncIn,
)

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


def _guess(fields: list[str], names: tuple[str, ...], taken: set[str]) -> str | None:
    free = [f for f in fields if f not in taken]
    for match in (lambda f, n: f.lower() == n, lambda f, n: n in f.lower()):
        for name in names:
            for field in free:
                if match(field, name):
                    taken.add(field)
                    return field
    return None


def describe(note_types: list[NoteTypeIn]) -> list[NoteTypeOut]:
    """The note types of a deck with a readable sample and a suggestion for the fields."""
    out = []
    for note_type in note_types:
        taken: set[str] = set()
        out.append(
            NoteTypeOut(
                name=note_type.name,
                cards=note_type.cards,
                fields=note_type.fields,
                sample={k: text.plain(v)[:120] for k, v in note_type.sample.items()},
                guess_word=_guess(note_type.fields, _WORD, taken),
                guess_reading=_guess(note_type.fields, _READING, taken),
                guess_meaning=_guess(note_type.fields, _MEANING, taken),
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


def card_state(card: CardIn) -> VocabState:
    # Anki's card types: 0 new, 1 learning, 2 review, 3 relearning.
    match card.type:
        case 0:
            return VocabState.NEW
        case 2:
            return VocabState.MATURE if card.interval >= MATURE_DAYS else VocabState.YOUNG
        case _:
            return VocabState.LEARNING


def _vocab_values(deck: DeckIn, note: NoteIn) -> dict[str, Any] | None:
    """The columns of a word, or None without one. The best card counts: knowing 食べる in one direction is
    enough to read it."""
    fields, cards = note.fields, note.cards
    wanted = [deck.word_field, deck.meaning_field, *filter(None, [deck.reading_field])]
    if missing := [f for f in wanted if f not in fields]:
        raise AnkiError(
            f"The note type '{deck.note_type}' has no field '{missing[0]}' now. Press Change fields."
        )
    raw_word = fields[deck.word_field]
    word = text.word(raw_word)
    if not word:
        return None
    reading = text.reading(raw_word)
    if deck.reading_field:
        raw = fields[deck.reading_field]
        reading = text.reading(raw) or text.plain(raw) or reading
    return {
        "mapping_id": deck.id,
        "word": word,
        "reading": reading,
        "meaning": text.plain(fields[deck.meaning_field]),
        "state": max((card_state(c) for c in cards), key=_ORDER.index).value,
        # Anki stores a learning step under a day as negative seconds.
        "interval_days": max(0, *(c.interval for c in cards)),
        "reps": sum(c.reps for c in cards),
        "lapses": sum(c.lapses for c in cards),
        "suspended": all(c.queue == -1 for c in cards),
    }


class Found(NamedTuple):
    """The values of each note, and how many notes have no word."""

    notes: dict[int, dict[str, Any]]
    skipped: int


def sync(db: Session, user_id: int, sent: SyncIn) -> SyncRun:
    if not sent.decks:
        raise ConflictError("Set up a deck first.")
    # Takes a while with a large collection, so it comes before anything that needs a database connection.
    return store(db, user_id, sent, words_in(sent.decks))


def words_in(decks: list[DeckIn]) -> Found:
    if sum(len(deck.notes) for deck in decks) > NOTES_MAX:
        raise TooLargeError(
            f"Your decks have more than {NOTES_MAX:,} notes together, the most Monjin can take. "
            "Remove one of them. Nothing was changed."
        )
    notes: dict[int, dict[str, Any]] = {}
    skipped = 0
    for deck in decks:
        if not deck.notes:
            # A renamed deck looks like an empty one. Never answer that by deleting the vocabulary.
            raise AnkiError(
                f"Anki has no '{deck.note_type}' cards in '{deck.deck}'. "
                "Was the deck renamed? Nothing was changed."
            )
        found = {note.id: _vocab_values(deck, note) for note in deck.notes}
        if not any(found.values()):
            # The wrong field is set up. Going on would delete every word of this deck.
            raise AnkiError(
                f"The field '{deck.word_field}' is empty on every card in '{deck.deck}'. "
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


def store(db: Session, user_id: int, sent: SyncIn, found: Found) -> SyncRun:
    """Make one user's words match what the page has read."""
    _lock_words(db, user_id)
    # Only the sender's own decks are in the comparison, so nobody can name someone else's.
    own = [MappingOut.model_validate(m).model_dump() for m in vocab_dao.mappings(db, user_id)]
    if [deck.model_dump(exclude={"notes"}) for deck in sent.decks] != own:
        raise ConflictError("Your decks were changed during the sync. No word was changed. Sync again.")
    last = vocab_dao.last_sync(db, user_id)
    if (last.id if last else None) != sent.last_sync:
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
