import asyncio
import dataclasses
import json
import re
import time
from typing import Any

import pytest
from pydantic import ValidationError

from app.anki import text
from app.core.config import REPO_ROOT
from app.daos import owner
from app.routers import anki as anki_router
from app.schemas.anki import (
    CARDS_MAX,
    FIELD_MAX,
    CardIn,
    DeckIn,
    MappingOut,
    NoteIn,
    NoteTypeIn,
    NoteTypesIn,
    SyncIn,
)
from app.services import anki_service
from tests.conftest import MAPPING, read_anki
from tests.fake_anki import FIELDS, card


def words(client, **params):
    return {v["word"]: v for v in client.get("/api/vocab", params=params).json()["items"]}


@pytest.fixture
def sync(mapped, anki):
    """Reads the invented Anki and sends its cards."""
    return lambda: mapped.post("/api/anki/sync", json=read_anki(mapped, anki))


@pytest.mark.parametrize(
    ("raw", "word", "reading"),
    [
        ("食[た]べる", "食べる", "たべる"),
        ("日本[にほん] 語[ご]", "日本語", "にほんご"),
        ("お茶[ちゃ]", "お茶", "おちゃ"),
        ("お茶[おちゃ]", "お茶", "おちゃ"),
        ("お 母[かあ]さん", "お母さん", "おかあさん"),
        ("飼[か]い犬[いぬ]", "飼い犬", "かいいぬ"),
        ("飼[か]い 犬[いぬ]", "飼い犬", "かいいぬ"),
        ("<b>水</b>[sound:mizu.mp3]", "水", None),
        ("<ruby>食<rp>(</rp><rt>た</rt><rp>)</rp></ruby>べる", "食べる", "たべる"),
        ("<ruby>日<rt>に</rt>本<rt>ほん</rt></ruby>", "日本", "にほん"),
        ("&nbsp;", "", None),
        ("\0水", "水", None),
    ],
)
def test_word_and_reading(raw, word, reading):
    assert (text.word(raw), text.reading(raw)) == (word, reading)


def test_unclosed_tags_and_a_lone_bracket():
    assert text.plain("cat<style>.a{color:red}") == "cat"
    assert text.plain('cat <img src="data:abc') == "cat"
    assert text.plain("a < b, 1 <3") == "a < b, 1 <3"
    assert text.plain("cat [sound:x") == "cat"
    assert text.plain('<span title="a<b">cat</span>') == "cat"


@pytest.mark.parametrize(
    "piece",
    ["<style", "<rt", "<rt>", "<rp>", "<ruby", "<br", "<", "[sound:", "a", "a[", "a[b]", "食[", "&", "お茶"],
)
def test_no_text_keeps_the_server_busy(piece):
    """A pattern that starts over at every character takes time that grows with the square of the length."""
    long = piece * (300_000 // len(piece))
    start = time.perf_counter()
    text.word(long)
    text.reading(long)
    assert time.perf_counter() - start < 5


def test_note_types_come_with_a_sample_and_suggested_fields(client, anki):
    sample = {k: v["value"] for k, v in anki.cards[0]["fields"].items()}
    small = {"name": "Basic", "cards": 1, "fields": ["Front", "Back"], "sample": {}}
    vocab = {"name": "Vocab", "cards": 5, "fields": FIELDS, "sample": sample}
    found, other = client.post("/api/anki/note-types", json=[small, vocab]).json()
    assert (found["name"], found["cards"]) == ("Vocab", 5)
    assert (other["guess_word"], other["guess_reading"], other["guess_meaning"]) == ("Front", None, "Back")
    assert (found["guess_word"], found["guess_reading"], found["guess_meaning"]) == (
        "Expression",
        "Reading",
        "Meaning",
    )
    assert found["sample"]["Meaning"] == "to eat; to live on"


def test_sync(mapped, sync):
    run = sync().json()
    assert {k: run[k] for k in ("added", "updated", "removed", "skipped", "total")} == {
        "added": 4,
        "updated": 0,
        "removed": 0,
        "skipped": 1,
        "total": 4,
    }
    found = words(mapped)
    assert {w: v["state"] for w, v in found.items()} == {
        "食べる": "mature",
        "水": "young",
        "学校": "learning",
        "猫": "new",
    }
    assert found["食べる"]["reading"] == "たべる"
    assert found["学校"]["interval_days"] == 0
    stats = mapped.get("/api/vocab/stats").json()
    assert (stats["total"], stats["counts"]["mature"], stats["last_sync"]["total"]) == (4, 1, 4)


def test_a_second_sync_changes_only_what_changed(mapped, anki, sync):
    sync()
    before = words(mapped)["水"]["id"]
    anki.cards[1]["interval"] = 21
    del anki.cards[3]
    run = sync().json()
    assert (run["added"], run["updated"], run["removed"]) == (0, 1, 1)
    assert (words(mapped)["水"]["state"], words(mapped)["水"]["id"]) == ("mature", before)


@pytest.mark.parametrize("mature_first", [True, False])
def test_the_best_card_of_a_note_counts(mapped, anki, mature_first, sync):
    kw: Any = {"Expression": "犬", "Meaning": "dog"}
    mature, new = card(9, 0, interval=40, **kw), card(9, 1, type_=0, interval=0, queue=-1, **kw)
    anki.cards[:] = [mature, new] if mature_first else [new, mature]
    sync()
    dog = words(mapped)["犬"]
    assert (dog["state"], dog["interval_days"], dog["suspended"], dog["lapses"]) == ("mature", 40, False, 2)


def test_a_renamed_deck_never_wipes_the_vocabulary(mapped, anki, sync):
    sync()
    anki.cards.clear()
    res = sync()
    assert res.status_code == 422 and "Nothing was changed" in res.json()["detail"]
    assert len(words(mapped)) == 4


def test_the_wrong_word_field_never_wipes_the_vocabulary(mapped, anki, sync):
    sync()
    mapped.put("/api/anki/mappings", json={**MAPPING, "word_field": "Audio"})
    res = sync()
    assert res.status_code == 422 and "'Audio' is empty" in res.json()["detail"]
    assert len(words(mapped)) == 4


def test_only_one_change_of_the_words_at_a_time(mapped, new_session, sync):
    user_id = int(mapped.headers["x-monjin-account"])
    with new_session() as another_process:
        assert owner.lock_words(another_process, user_id)
        assert sync().status_code == 409
        assert mapped.put("/api/anki/mappings", json=MAPPING).status_code == 409
        assert mapped.delete("/api/anki/mappings/1").status_code == 409
    assert mapped.delete("/api/anki/mappings/1").status_code == 204


def test_someone_elses_sync_stops_nobody(mapped, new_session, sync):
    with new_session() as db:
        assert owner.lock_words(db, 999)
        assert sync().status_code == 200


def test_decks_changed_while_anki_is_read(mapped, anki, sync):
    sync()
    read = read_anki(mapped, anki)
    mapped.put("/api/anki/mappings", json={**MAPPING, "word_field": "Reading"})
    res = mapped.post("/api/anki/sync", json=read)
    assert res.status_code == 409 and "changed during the sync" in res.json()["detail"]
    assert "食べる" in words(mapped)


def test_a_deck_left_out_never_wipes_its_words(mapped, anki, sync):
    mapped.put("/api/anki/mappings", json={**MAPPING, "deck": "Test::Core"})
    sync()
    read = read_anki(mapped, anki)
    del read["decks"][1]
    assert mapped.post("/api/anki/sync", json=read).status_code == 409
    assert mapped.post("/api/anki/sync", json={**read, "decks": []}).status_code == 409
    assert len(words(mapped)) == 4


def test_an_older_sync_never_overwrites_a_newer_one(mapped, anki, sync):
    """The first one has read Anki, and the second one starts and finishes before the first one writes."""
    first = read_anki(mapped, anki)
    anki.cards.append(card(9, Expression="犬", Meaning="dog"))
    assert sync().status_code == 200
    res = mapped.post("/api/anki/sync", json=first)
    assert res.status_code == 409 and "Another sync" in res.json()["detail"]
    assert "犬" in words(mapped)


def test_the_upload_and_the_conversion_hold_no_database_connection(sync, engine, monkeypatch):
    in_use = []
    real = anki_service.words_in

    def spy(decks):
        in_use.append(engine.pool.checkedout())
        return real(decks)

    monkeypatch.setattr(anki_service, "words_in", spy)
    assert sync().status_code == 200
    assert in_use == [0]


def test_too_much_for_one_sync(mapped, anki, sync, monkeypatch):
    sync()
    read = read_anki(mapped, anki)
    with monkeypatch.context() as patch:
        patch.setattr(anki_service, "NOTES_MAX", 4)
        res = mapped.post("/api/anki/sync", json=read)
        assert res.status_code == 413 and "Remove one" in res.json()["detail"]
    monkeypatch.setattr(anki_router, "SYNC_MAX_BYTES", 100)
    assert mapped.post("/api/anki/sync", json=read).status_code == 413
    # Without a length, the size only shows while it arrives.
    in_parts = (part.encode() for part in json.dumps(read))
    assert mapped.post("/api/anki/sync", content=in_parts).status_code == 413
    assert len(words(mapped)) == 4


GOOD = {"type": 0, "queue": 0, "interval": 0, "reps": 0, "lapses": 0}
NOTE = {"id": 1, "fields": {}, "cards": [GOOD]}
DECK = {"id": 1, **MAPPING, "notes": []}


@pytest.mark.parametrize(
    "sent",
    [
        {"last_sync": None, "decks": [0] * 5000},
        {"last_sync": None, "decks": [{**DECK, "notes": [{}] * 5000}]},
        {"last_sync": None, "decks": [{**DECK, "notes": [{**NOTE, "cards": [0] * 1000}]}]},
        {
            "last_sync": None,
            "decks": [{**DECK, "notes": [{**NOTE, "fields": {str(i): i for i in range(5000)}}]}],
        },
        {
            "last_sync": None,
            "decks": [{**DECK, "notes": [{**NOTE, "fields": {str(i): "" for i in range(501)}}]}],
        },
    ],
)
def test_many_mistakes_cost_no_more_than_one(sent):
    """schemas/anki.py says why the first one has to be the last one."""
    with pytest.raises(ValidationError) as e:
        SyncIn.model_validate_json(json.dumps(sent))
    assert e.value.error_count() < 10


def test_the_note_types_of_a_deck_have_limits(client, monkeypatch):
    with pytest.raises(ValidationError) as e:
        NoteTypesIn.validate_python([{}] * 5000)
    assert e.value.error_count() < 10
    assert client.post("/api/anki/note-types", json=[{}]).status_code == 422
    monkeypatch.setattr(anki_router, "NOTE_TYPES_MAX_BYTES", 1)
    assert client.post("/api/anki/note-types", json=[]).status_code == 413


def test_one_sync_per_account_from_the_upload_on(mapped, anki, sync, monkeypatch):
    read = read_anki(mapped, anki)
    during = []
    real = anki_service.words_in

    def spy(decks):
        during.append(mapped.post("/api/anki/sync", json=read).status_code)
        return real(decks)

    with monkeypatch.context() as patch:
        patch.setattr(anki_service, "words_in", spy)
        assert mapped.post("/api/anki/sync", json=read).status_code == 200
    assert during == [409]
    assert sync().status_code == 200


def test_waiting_for_a_turn_ends(mapped, sync, monkeypatch):
    monkeypatch.setattr(anki_router, "WAIT_SECONDS", 0.01)
    with monkeypatch.context() as patch:
        patch.setattr(anki_router, "_turns", asyncio.Semaphore(0))
        assert sync().status_code == 503
    assert sync().status_code == 200


def test_an_upload_that_never_ends_doesnt_lock_the_account(mapped, sync, monkeypatch):
    with monkeypatch.context() as patch:
        patch.setattr(anki_router, "UPLOAD_SECONDS", 0)
        assert sync().status_code == 503
    assert sync().status_code == 200


@pytest.mark.parametrize("model", [CardIn, NoteIn, DeckIn, SyncIn, NoteTypeIn], ids=lambda m: m.__name__)
def test_the_website_sends_what_the_backend_reads(model):
    """types.ts repeats them by hand. svelte-check then holds lib/anki.ts to types.ts."""
    source = (REPO_ROOT / "frontend/src/lib/types.ts").read_text(encoding="utf-8")
    interface = re.search(rf"interface {model.__name__} (?:extends (\w+) )?\{{(.*?)\n\}}", source, re.S)
    assert interface
    own = (
        {f.name for f in dataclasses.fields(model)}
        if dataclasses.is_dataclass(model)
        else set(model.model_fields)
    )
    if interface[1]:
        own -= set(MappingOut.model_fields)
    assert set(re.findall(r"^\t(\w+):", interface[2], re.M)) == own


def test_what_a_note_may_hold(mapped, anki):
    read = read_anki(mapped, anki)
    note = read["decks"][0]["notes"][0]
    most = {"type": 2, "queue": 2, "interval": 2**31 - 1, "reps": 1_000_000, "lapses": 1_000_000}
    note.update(id=2**63 - 1, cards=[most] * CARDS_MAX)
    note["fields"]["Expression"] = "長" * FIELD_MAX
    assert mapped.post("/api/anki/sync", json=read).status_code == 200
    read["last_sync"] = mapped.get("/api/vocab/stats").json()["last_sync"]["id"]
    changes: list[dict[str, Any]] = [
        {"id": 2**63},
        {"cards": []},
        {"cards": [most] * (CARDS_MAX + 1)},
        {"cards": [{**most, "interval": 2**31}]},
        {"cards": [{**most, "reps": -1}]},
        {"fields": {**note["fields"], "Expression": "長" * (FIELD_MAX + 1)}},
    ]
    for change in changes:
        read["decks"][0]["notes"][0] = {**note, **change}
        res = mapped.post("/api/anki/sync", content=json.dumps(read))
        assert res.status_code == 422 and "decks.0.notes.0" in res.json()["detail"], change
    # Half a character, which PostgreSQL can't store.
    note["fields"]["Expression"] = "\ud83d"
    read["decks"][0]["notes"][0] = note
    for broken in ("{", json.dumps(read)):
        assert mapped.post("/api/anki/sync", content=broken).status_code == 422
    assert len(words(mapped)) == 4


def test_one_very_long_word_doesnt_stop_the_sync(mapped, anki, sync):
    # Nothing in it repeats, so it can't be compressed.
    long = "".join(chr(0x4E00 + i * 7) for i in range(2500))
    anki.cards.append(card(9, Expression=long, Meaning="a whole text"))
    assert sync().status_code == 200
    assert long in words(mapped)


def test_a_renamed_field_is_named(mapped, sync):
    mapped.put("/api/anki/mappings", json={**MAPPING, "meaning_field": "Gone"})
    res = sync()
    assert res.status_code == 422 and "'Gone'" in res.json()["detail"]


def test_saving_a_deck_twice_updates_it_and_deleting_it_removes_its_words(mapped, sync):
    mapped.put("/api/anki/mappings", json={**MAPPING, "reading_field": None})
    [mapping] = mapped.get("/api/anki/mappings").json()
    assert mapping["reading_field"] is None
    sync()
    assert mapped.delete(f"/api/anki/mappings/{mapping['id']}").status_code == 204
    assert words(mapped) == {}
    assert sync().status_code == 409


def test_vocab_search_and_pages(mapped, anki, sync):
    sync()
    assert list(words(mapped, q="たべ")) == ["食べる"]
    assert list(words(mapped, q="WATER")) == ["水"]
    anki.cards[0]["fields"]["Meaning"]["value"] = "Übung"
    sync()
    assert list(words(mapped, q="übung")) == ["食べる"]
    assert list(words(mapped, q="%")) == []
    assert list(words(mapped, q="water\0")) == ["水"]
    assert list(words(mapped, state="new")) == ["猫"]
    pages = [list(words(mapped, offset=o, limit=2)) for o in (0, 2)]
    assert len({w for p in pages for w in p}) == 4
