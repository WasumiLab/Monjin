from typing import Any

import httpx
import pytest

from app.anki import text
from app.anki.client import CARD_KEYS, READ_ACTIONS, AnkiClient, _quote
from app.daos import owner
from app.exceptions import AnkiBusyError, AnkiError, AnkiUnavailableError
from tests.conftest import MAPPING
from tests.fake_anki import FakeAnki, card


def words(client, **params):
    return {v["word"]: v for v in client.get("/api/vocab", params=params).json()["items"]}


def test_a_write_action_is_never_sent(anki):
    client = AnkiClient("http://anki.test", anki.transport())
    for action in ("addNote", "updateNoteFields", "deleteNotes", "setDueDate", "sync"):
        with pytest.raises(ValueError):
            client.call(action)
    assert anki.calls == []
    # Spelled out, so that allowing one more action takes a second, deliberate change here.
    assert READ_ACTIONS == {"version", "deckNames", "modelNames", "modelFieldNames", "findCards", "cardsInfo"}


def test_only_the_used_part_of_a_card_is_asked_for(anki):
    client = AnkiClient("http://anki.test", anki.transport())
    client.cards_info([10])
    assert anki.params == {"cards": [10], "fields": list(CARD_KEYS)}


def test_an_older_ankiconnect_without_the_fields_option():
    old = FakeAnki(knows_fields=False)
    [found] = AnkiClient("http://anki.test", old.transport()).cards_info([10])
    assert set(found) == set(CARD_KEYS)
    assert old.calls == ["cardsInfo", "cardsInfo"]


def test_anki_open_but_not_answering():
    def hang(_):
        raise httpx.ReadTimeout("slow")

    with pytest.raises(AnkiBusyError):
        AnkiClient("http://anki.test", httpx.MockTransport(hang)).version()


def test_anki_closed():
    def refuse(_):
        raise httpx.ConnectError("refused")

    with pytest.raises(AnkiUnavailableError):
        AnkiClient("http://anki.test", httpx.MockTransport(refuse)).version()


@pytest.mark.parametrize(
    "answer", [httpx.Response(404), httpx.Response(200, text="<html>"), httpx.Response(200, json=[1])]
)
def test_another_program_on_the_port(answer):
    with pytest.raises(AnkiError):
        AnkiClient("http://anki.test", httpx.MockTransport(lambda _: answer)).version()


def test_search_terms_are_literal():
    assert _quote('My "N5"_*') == r'"My \"N5\"\_\*"'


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


def test_note_types_come_with_a_sample_and_suggested_fields(client):
    [found] = client.get("/api/anki/note-types", params={"deck": "Test"}).json()
    assert (found["name"], found["cards"]) == ("Vocab", 5)
    assert (found["guess_word"], found["guess_reading"], found["guess_meaning"]) == (
        "Expression",
        "Reading",
        "Meaning",
    )
    assert found["sample"]["Meaning"] == "to eat; to live on"


def test_sync(mapped):
    run = mapped.post("/api/anki/sync").json()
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


def test_a_second_sync_changes_only_what_changed(mapped, anki):
    mapped.post("/api/anki/sync")
    before = words(mapped)["水"]["id"]
    anki.cards[1]["interval"] = 21
    del anki.cards[3]
    run = mapped.post("/api/anki/sync").json()
    assert (run["added"], run["updated"], run["removed"]) == (0, 1, 1)
    assert (words(mapped)["水"]["state"], words(mapped)["水"]["id"]) == ("mature", before)


@pytest.mark.parametrize("mature_first", [True, False])
def test_the_best_card_of_a_note_counts(mapped, anki, mature_first):
    kw: Any = {"Expression": "犬", "Meaning": "dog"}
    mature, new = card(9, 0, interval=40, **kw), card(9, 1, type_=0, interval=0, queue=-1, **kw)
    anki.cards[:] = [mature, new] if mature_first else [new, mature]
    mapped.post("/api/anki/sync")
    dog = words(mapped)["犬"]
    assert (dog["state"], dog["interval_days"], dog["suspended"], dog["lapses"]) == ("mature", 40, False, 2)


def test_a_renamed_deck_never_wipes_the_vocabulary(mapped, anki):
    mapped.post("/api/anki/sync")
    anki.cards.clear()
    res = mapped.post("/api/anki/sync")
    assert res.status_code == 502 and "Nothing was changed" in res.json()["detail"]
    assert len(words(mapped)) == 4


def test_the_wrong_word_field_never_wipes_the_vocabulary(mapped, anki):
    mapped.post("/api/anki/sync")
    mapped.put("/api/anki/mappings", json={**MAPPING, "word_field": "Audio"})
    res = mapped.post("/api/anki/sync")
    assert res.status_code == 502 and "'Audio' is empty" in res.json()["detail"]
    assert len(words(mapped)) == 4


def test_only_one_change_of_the_words_at_a_time(mapped, new_session):
    user_id = int(mapped.headers["x-monjin-account"])
    with new_session() as another_process:
        assert owner.lock_words(another_process, user_id)
        assert mapped.post("/api/anki/sync").status_code == 409
        assert mapped.put("/api/anki/mappings", json=MAPPING).status_code == 409
        assert mapped.delete("/api/anki/mappings/1").status_code == 409
    assert mapped.delete("/api/anki/mappings/1").status_code == 204


def test_someone_elses_sync_stops_nobody(mapped, new_session):
    with new_session() as db:
        assert owner.lock_words(db, 999)
        assert mapped.post("/api/anki/sync").status_code == 200


def test_decks_changed_while_anki_is_read(mapped, anki, engine):
    """Reading takes no lock and no database connection, so the setup can change under it."""
    mapped.post("/api/anki/sync")
    in_use = []
    answer = anki.do_cardsInfo

    def changes_the_setup(cards, **options):
        in_use.append(engine.pool.checkedout())
        mapped.put("/api/anki/mappings", json={**MAPPING, "word_field": "Reading"})
        return answer(cards, **options)

    anki.do_cardsInfo = changes_the_setup
    res = mapped.post("/api/anki/sync")
    assert res.status_code == 409 and "changed during the sync" in res.json()["detail"]
    assert "食べる" in words(mapped)
    assert in_use == [0]


def test_an_older_sync_never_overwrites_a_newer_one(mapped, anki):
    """The first one has read Anki, and the second one starts and finishes before the first one writes."""
    answer = anki.do_cardsInfo
    overtaken: list[Any] = []

    def is_overtaken(cards, **options):
        found = answer(cards, **options)
        if not overtaken:
            overtaken.append(True)
            anki.cards.append(card(9, Expression="犬", Meaning="dog"))
            overtaken.append(mapped.post("/api/anki/sync").status_code)
        return found

    anki.do_cardsInfo = is_overtaken
    res = mapped.post("/api/anki/sync")
    assert overtaken == [True, 200]
    assert res.status_code == 409 and "Another sync" in res.json()["detail"]
    assert "犬" in words(mapped)


def test_one_very_long_word_doesnt_stop_the_sync(mapped, anki):
    long = "".join(
        chr(0x4E00 + i * 7) for i in range(2500)
    )  # nothing in it repeats, so it can't be compressed
    anki.cards.append(card(9, Expression=long, Meaning="a whole text"))
    assert mapped.post("/api/anki/sync").status_code == 200
    assert long in words(mapped)


def test_a_renamed_field_is_named(mapped):
    mapped.put("/api/anki/mappings", json={**MAPPING, "meaning_field": "Gone"})
    res = mapped.post("/api/anki/sync")
    assert res.status_code == 502 and "'Gone'" in res.json()["detail"]


def test_saving_a_deck_twice_updates_it_and_deleting_it_removes_its_words(mapped):
    mapped.put("/api/anki/mappings", json={**MAPPING, "reading_field": None})
    [mapping] = mapped.get("/api/anki/mappings").json()
    assert mapping["reading_field"] is None
    mapped.post("/api/anki/sync")
    assert mapped.delete(f"/api/anki/mappings/{mapping['id']}").status_code == 204
    assert words(mapped) == {}
    assert mapped.post("/api/anki/sync").status_code == 409


def test_vocab_search_and_pages(mapped, anki):
    mapped.post("/api/anki/sync")
    assert list(words(mapped, q="たべ")) == ["食べる"]
    assert list(words(mapped, q="WATER")) == ["水"]
    anki.cards[0]["fields"]["Meaning"]["value"] = "Übung"
    mapped.post("/api/anki/sync")
    assert list(words(mapped, q="übung")) == ["食べる"]
    assert list(words(mapped, q="%")) == []
    assert list(words(mapped, q="water\0")) == ["水"]
    assert list(words(mapped, state="new")) == ["猫"]
    pages = [list(words(mapped, offset=o, limit=2)) for o in (0, 2)]
    assert len({w for p in pages for w in p}) == 4
