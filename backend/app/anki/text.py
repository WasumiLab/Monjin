"""Anki field contents → plain text."""

import html
import re

# Anyone with an account can send a text here. A pattern that searches to the end of the text and fails, again
# from every position, would keep the server busy. So each one stops at the next opening bracket, or takes the
# rest of the text when the closing one is missing, as a browser does with an unclosed tag.
_SOUND = re.compile(r"\[(?:sound|anki):[^\]]*(?:\]|\Z)")
_HIDDEN = re.compile(r"<(style|script)\b.*?(?:</\1>|\Z)", re.S | re.I)
_RUBY_READING = re.compile(r"<r[tp]\b[^<>]*>(?:(?!<r[tp]\b).)*?</r[tp]>", re.S | re.I)
_RUBY_PAREN = re.compile(r"<rp\b[^<>]*>(?:(?!<rp\b).)*?</rp>", re.S | re.I)
_RUBY_START = re.compile(r"<ruby\b[^<>]*>", re.I)
_RUBY_TEXT = re.compile(r"<rt\b[^<>]*>((?:(?!<rt\b).)*?)</rt>", re.S | re.I)
_BREAK = re.compile(r"<(?:br|/div|/p|/li)\b[^<>]*>", re.I)
# A letter after it makes < a tag. In "a < b" it is text.
_TAG = re.compile(r"<[a-z/!?][^>]*(?:>|\Z)", re.I)
# Anki's furigana notation: 食[た]べる, with a space where a new reading group starts.
# The lookbehind lets it begin only where a run of characters begins, not at each one of them.
_FURIGANA = re.compile(r" ?(?<![^\s\[\]])([^\s\[\]]+)\[([^\[\]]*)\]")
_KANJI = r"[\u3400-\u9fff\uf900-\ufaff々〆ヶ]"
_KANJI_RUN = re.compile(rf"^(.*?)({_KANJI}.*)$", re.S)


def plain(value: str) -> str:
    """Tags, sounds and entities removed. Line breaks become '; '."""
    value = value.replace("\0", "")  # PostgreSQL refuses a text with this character
    value = _HIDDEN.sub("", _SOUND.sub("", value))
    value = _TAG.sub("", _BREAK.sub("\n", _RUBY_READING.sub("", value)))
    lines = (re.sub(r"[ \t\u00a0]+", " ", line).strip() for line in html.unescape(value).split("\n"))
    return "; ".join(line for line in lines if line)


def word(value: str) -> str:
    """The word as written, without furigana: 食[た]べる → 食べる."""
    return _FURIGANA.sub(r"\1", plain(value)).strip()


def reading(value: str) -> str | None:
    """The kana reading from furigana, as 食[た]べる or as HTML ruby. None without furigana."""
    value = _RUBY_START.sub(" ", _RUBY_PAREN.sub("", value))
    text = plain(_RUBY_TEXT.sub(r"[\1]", value))
    if not _FURIGANA.search(text):
        return None

    def kana(m: re.Match[str]) -> str:
        if not m[2]:
            return m[1]
        run = _KANJI_RUN.match(m[1])
        before = run[1] if run else ""
        # The bracket should cover everything since the last space, as in お茶[おちゃ]. Many cards have
        # お茶[ちゃ] instead, so kana that the reading leaves out is put back. Right after another
        # bracket, as in 飼[か]い犬[いぬ], the kana always belongs to the word before.
        after_bracket = text[max(0, m.start() - 1) : m.start()] == "]" and not m[0].startswith(" ")
        covered = m[2].startswith(before) and not after_bracket
        return m[2] if covered else before + m[2]

    return _FURIGANA.sub(kana, text).replace(" ", "").strip()
