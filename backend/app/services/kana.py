"""The kana check: the 46 basic characters of each script and the romaji accepted for them."""

import random
import unicodedata

from app.schemas.profile import KanaAnswer, KanaResult, Script

CHECK_SIZE = 10

_HIRAGANA = dict(
    zip(
        "あいうえおかきくけこさしすせそたちつてとなにぬねのはひふへほまみむめもやゆよらりるれろわをん",
        (
            "a i u e o ka ki ku ke ko sa shi su se so ta chi tsu te to na ni nu ne no "
            "ha hi fu he ho ma mi mu me mo ya yu yo ra ri ru re ro wa wo n"
        ).split(),
        strict=True,
    )
)
# Other common spellings, first of all the ones a Japanese keyboard takes.
_ALSO = {"shi": {"si"}, "chi": {"ti"}, "tsu": {"tu"}, "fu": {"hu"}, "wo": {"o"}, "n": {"nn"}}
_KATAKANA_OFFSET = ord("ア") - ord("あ")

TABLES: dict[Script, dict[str, str]] = {
    "hiragana": _HIRAGANA,
    "katakana": {chr(ord(k) + _KATAKANA_OFFSET): v for k, v in _HIRAGANA.items()},
}


def script_of(char: str) -> Script | None:
    return next((s for s, table in TABLES.items() if char in table), None)


def draw(scripts: list[Script]) -> list[str]:
    """CHECK_SIZE characters, split evenly over the scripts."""
    chars: list[str] = []
    for i, script in enumerate(scripts):
        share = CHECK_SIZE // len(scripts) + (i < CHECK_SIZE % len(scripts))
        chars += random.sample(list(TABLES[script]), share)
    return chars


def grade(item: KanaAnswer) -> KanaResult:
    script = script_of(item.char)
    assert script is not None  # the service checks it
    expected = TABLES[script][item.char]
    # A Japanese keyboard can also send full-width letters: ｋａ.
    answer = unicodedata.normalize("NFKC", item.answer).strip().lower()
    # With the Japanese keyboard on, "ka" arrives as か. Typing it takes the same knowledge.
    typed = {item.char}
    if script == "katakana":
        typed.add(chr(ord(item.char) - _KATAKANA_OFFSET))
    correct = answer in {expected, *_ALSO.get(expected, set())} | typed
    return KanaResult(char=item.char, correct=correct, expected=expected)
