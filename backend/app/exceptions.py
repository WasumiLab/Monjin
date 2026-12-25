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


class TooLargeError(MonjinError):
    status_code = 413


class AnkiError(MonjinError):
    """What the page read from Anki doesn't fit, so nothing was changed."""

    status_code = 422
