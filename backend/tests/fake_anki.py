"""A stand-in for AnkiConnect with invented cards, answering in the real add-on's format.

For the website without Anki: scripts/dev.sh --demo. The tests take their cards from it.
"""

import json
import re
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

FIELDS = ["Expression", "Reading", "Meaning", "Audio"]


def card(
    note: int, ord_: int = 0, *, type_: int = 2, interval: int = 30, queue: int | None = None, **fields: str
):
    values = {"Expression": "", "Reading": "", "Meaning": "", "Audio": "[sound:x.mp3]", **fields}
    return {
        "cardId": note * 10 + ord_,
        "note": note,
        "ord": ord_,
        "deckName": "Test::Core",
        "modelName": "Vocab",
        "fields": {k: {"value": v, "order": i} for i, (k, v) in enumerate(values.items())},
        "type": type_,
        "queue": type_ if queue is None else queue,
        "interval": interval,
        "due": 0,
        "reps": 5,
        "lapses": 1,
    }


def default_cards() -> list[dict[str, Any]]:
    def word(note, expression, reading, meaning, **kw):
        return card(note, Expression=expression, Reading=reading, Meaning=meaning, **kw)

    return [
        word(1, "食べる", "食[た]べる", "to eat<br>to live on", interval=90),
        word(2, "<b>水</b>", "みず", "water &amp; more", interval=20),
        word(3, "学校", "がっこう", "school", type_=1, interval=-600),
        word(4, "猫", "ねこ", "cat", type_=0, interval=0),
        word(5, "", "", "a note without a word", type_=0, interval=0),
    ]


class FakeAnki:
    def __init__(self) -> None:
        self.cards = default_cards()

    def answer(self, body: dict[str, Any]) -> dict[str, Any]:
        action, params = body["action"], body.get("params", {})
        try:
            return {"result": getattr(self, f"do_{action}")(**params), "error": None}
        except AttributeError:
            return {"result": None, "error": "unsupported action"}
        except TypeError as e:
            return {"result": None, "error": str(e)}

    def do_requestPermission(self):
        return {"permission": "granted", "requireApikey": False, "version": 6}

    def do_version(self):
        return 6

    def do_sync(self):
        return None

    def do_deckNames(self):
        return ["Test", "Test::Core", "Empty"]

    def do_modelNames(self):
        return ["Basic", "Vocab"]

    def do_modelFieldNames(self, modelName):
        return FIELDS if modelName == "Vocab" else ["Front", "Back"]

    def do_findCards(self, query):
        parts = re.fullmatch(r'deck:"(.*)" note:"(.*)"', query)
        assert parts, f"unexpected search: {query}"
        deck, note = parts.groups()
        return [
            c["cardId"]
            for c in self.cards
            if c["modelName"] == note and (c["deckName"] == deck or c["deckName"].startswith(deck + "::"))
        ]

    def do_cardsInfo(self, cards, **options):
        keys = options.get("fields")
        found = {c["cardId"]: {k: v for k, v in c.items() if not keys or k in keys} for c in self.cards}
        return [found.get(i, {}) for i in cards]


class _Handler(BaseHTTPRequestHandler):
    anki = FakeAnki()
    # Like the add-on's own list: other websites have to ask first. Here nobody is asked, the answer is yes.
    websites: set[str] = set()

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        origin = self.headers.get("Origin", "")
        if body["action"] == "requestPermission":
            self.websites.add(origin)
        allowed = not origin or origin.startswith("http://127.0.0.1:") or origin in self.websites
        out = json.dumps(self.anki.answer(body)).encode() if allowed else b""
        self.send_response(200 if allowed else 403)
        self.send_header("Access-Control-Allow-Origin", origin if allowed else "http://localhost")
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8775
    print(f"Fake AnkiConnect on http://127.0.0.1:{port}")
    # With one thread, a connection that a browser opens in advance would block everything.
    ThreadingHTTPServer(("127.0.0.1", port), _Handler).serve_forever()
