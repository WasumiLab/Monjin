import re
from typing import get_args

import pytest

from app.core.config import REPO_ROOT, Settings
from app.schemas.profile import KanaAnswer, ProfileIn
from app.services import kana

PROFILE = {
    "hiragana": "most",
    "katakana": "some",
    "kanji": "some",
    "grammar": "none",
    "goal": "talk",
    "minutes_per_day": 20,
    "furigana": "unknown",
}


def test_save_and_change(client):
    assert client.get("/api/profile").json() == {"stated": None, "measured": []}
    client.put("/api/profile", json=PROFILE)
    client.put("/api/profile", json={**PROFILE, "goal": "read"})
    stated = client.get("/api/profile").json()["stated"]
    assert (stated["goal"], stated["grammar"]) == ("read", "none")
    assert client.put("/api/profile", json={**PROFILE, "goal": "fame"}).status_code == 422


def test_measured_skill_is_kept_apart_from_the_self_rating(client):
    client.put("/api/profile", json=PROFILE)
    answers = [("あ", "a"), ("し", "si"), ("つ", "su"), ("ア", "a")]
    body = {"answers": [{"char": c, "answer": a} for c, a in answers]}
    out = client.post("/api/profile/kana-check", json=body).json()
    assert [r["correct"] for r in out["results"]] == [True, True, False, True]
    assert out["results"][2]["expected"] == "tsu"
    profile = client.get("/api/profile").json()
    assert {m["skill"]: (m["correct"], m["total"]) for m in profile["measured"]} == {
        "hiragana": (2, 3),
        "katakana": (1, 1),
    }
    assert profile["stated"]["hiragana"] == "most"
    client.post("/api/profile/kana-check", json={"answers": [{"char": "つ", "answer": "tsu"}]})
    newest = {m["skill"]: m["correct"] for m in client.get("/api/profile").json()["measured"]}
    assert newest == {"hiragana": 1, "katakana": 1}


@pytest.mark.parametrize("answers", [["漢"], ["あ", "あ"]])
def test_answers_that_make_no_sense(client, answers):
    body = {"answers": [{"char": c, "answer": "a"} for c in answers]}
    assert client.post("/api/profile/kana-check", json=body).status_code == 400


def test_draw(client):
    both = client.get("/api/profile/kana-check", params={"script": ["hiragana", "katakana"]}).json()
    assert len(set(both)) == 10
    assert sum(kana.script_of(c) == "hiragana" for c in both) == 5
    one = client.get("/api/profile/kana-check", params={"script": "katakana"}).json()
    assert len(one) == 10 and {kana.script_of(c) for c in one} == {"katakana"}


def test_the_katakana_table():
    table = kana.TABLES["katakana"]
    assert "".join(table) == (
        "アイウエオカキクケコサシスセソタチツテトナニヌネノハヒフヘホマミムメモヤユヨラリルレロワヲン"
    )
    assert (table["ツ"], table["ン"], table["ヲ"]) == ("tsu", "n", "wo")


@pytest.mark.parametrize(
    ("char", "answer", "correct"),
    [
        ("か", " KA ", True),
        ("か", "ｋａ", True),
        ("か", "か", True),
        ("カ", "か", True),
        ("か", "カ", False),
        ("か", "", False),
    ],
)
def test_grading(char, answer, correct):
    assert kana.grade(KanaAnswer(char=char, answer=answer)).correct is correct


def test_the_website_offers_the_answers_the_backend_takes():
    """types.ts repeats them by hand. svelte-check then holds the questionnaire to types.ts."""
    source = (REPO_ROOT / "frontend/src/lib/types.ts").read_text(encoding="utf-8")
    interface = re.search(r"interface ProfileIn \{(.*?)\}", source, re.S)
    assert interface
    website = {
        key: set(re.findall(r"'(\w+)'", values))
        for key, values in re.findall(r"(\w+): ([^;]+);", interface[1])
    }
    backend = {name: set(get_args(field.annotation)) for name, field in ProfileIn.model_fields.items()}
    assert website == backend


def test_a_data_folder_with_a_tilde_or_a_relative_path(monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path))
    assert Settings(local_dir="~/data").local_dir == tmp_path / "data"
    assert Settings(local_dir="other").local_dir == REPO_ROOT / "other"
