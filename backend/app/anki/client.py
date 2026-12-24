"""Client for the AnkiConnect add-on, which answers while Anki is open."""

from typing import Any

import httpx

from app.core.config import settings
from app.exceptions import AnkiBusyError, AnkiError, AnkiUnavailableError

READ_ACTIONS = frozenset({"version", "deckNames", "modelNames", "modelFieldNames", "findCards", "cardsInfo"})
# What we use of a card. Without this list Anki also renders the question and answer of every card.
CARD_KEYS = ("note", "fields", "type", "interval", "queue", "reps", "lapses")
# Anki stands still for the learner while it answers one request.
BATCH = 250
READ_TIMEOUT = 60


class AnkiClient:
    def __init__(self, url: str | None = None, transport: httpx.BaseTransport | None = None):
        self.url = url or settings.anki_url
        # trust_env off: a system proxy must never see a request meant for this machine.
        self._http = httpx.Client(transport=transport, trust_env=False)

    def close(self) -> None:
        self._http.close()

    def call(self, action: str, *, timeout: float = READ_TIMEOUT, **params: Any) -> Any:
        if action not in READ_ACTIONS:
            raise ValueError(f"'{action}' is not an allowed AnkiConnect action")
        try:
            res = self._http.post(
                self.url,
                json={"action": action, "version": 6, "params": params},
                timeout=httpx.Timeout(timeout, connect=2),
            )
            res.raise_for_status()
            body = res.json()
        except httpx.ReadTimeout as e:
            raise AnkiBusyError() from e
        except httpx.TransportError as e:
            raise AnkiUnavailableError(self.url) from e
        except (httpx.HTTPStatusError, ValueError) as e:
            raise AnkiError(f"The program at {self.url} doesn't answer like AnkiConnect.") from e
        if not isinstance(body, dict) or "result" not in body:
            raise AnkiError(f"The program at {self.url} doesn't answer like AnkiConnect.")
        if body.get("error"):
            raise AnkiError(f"Anki reported: {body['error']}")
        return body["result"]

    def version(self) -> int:
        # Asked while a page is loading, so it gives up early.
        version: int = self.call("version", timeout=3)
        return version

    def decks(self) -> list[str]:
        return sorted(self.call("deckNames"))

    def fields(self, note_type: str) -> list[str]:
        names: list[str] = self.call("modelFieldNames", modelName=note_type)
        return names

    def note_types(self) -> list[str]:
        return sorted(self.call("modelNames"))

    def find_cards(self, deck: str, note_type: str) -> list[int]:
        """Cards in this deck and its subdecks."""
        ids: list[int] = self.call("findCards", query=f"deck:{_quote(deck)} note:{_quote(note_type)}")
        return ids

    def cards_info(self, card_ids: list[int]) -> list[dict[str, Any]]:
        cards: list[dict[str, Any]] = []
        for i in range(0, len(card_ids), BATCH):
            # A card deleted since findCards comes back as {}.
            cards += [{k: c[k] for k in CARD_KEYS} for c in self._card_batch(card_ids[i : i + BATCH]) if c]
        return cards

    def _card_batch(self, ids: list[int]) -> list[dict[str, Any]]:
        try:
            return list(self.call("cardsInfo", cards=ids, fields=list(CARD_KEYS)))
        except AnkiError:
            # An AnkiConnect from before the `fields` option refuses it.
            return list(self.call("cardsInfo", cards=ids))


def _quote(value: str) -> str:
    """An Anki search term taken literally: *, _, \\ and quotes have a meaning in a search."""
    for ch in '\\"*_':
        value = value.replace(ch, "\\" + ch)
    return f'"{value}"'
