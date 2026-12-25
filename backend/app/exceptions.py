"""Errors the learner can do something about. main.py answers with the message and the status code."""


class MonjinError(Exception):
    status_code = 400


class NotSignedInError(MonjinError):
    """The website answers this one with the sign-in page."""

    status_code = 401


class NotAllowedError(MonjinError):
    status_code = 403


class NotFoundError(MonjinError):
    status_code = 404


class ConflictError(MonjinError):
    status_code = 409


class OtherAccountError(MonjinError):
    """The page was loaded for another account than the one signed in now. The website loads it again."""

    status_code = 412


class BusyError(MonjinError):
    status_code = 503


class AnkiUnavailableError(MonjinError):
    status_code = 503

    def __init__(self, url: str):
        super().__init__(f"Can't reach Anki at {url}. Is Anki open, with AnkiConnect set to this port?")


class AnkiBusyError(MonjinError):
    status_code = 503

    def __init__(self) -> None:
        super().__init__("Anki is open but doesn't answer. Close any open window in Anki and try again.")


class AnkiError(MonjinError):
    """AnkiConnect answered, but with an error or something unexpected."""

    status_code = 502
