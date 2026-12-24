from datetime import UTC, datetime


def utcnow() -> datetime:
    """UTC without tzinfo: SQLite drops the offset, so a stored aware time would come back naive."""
    return datetime.now(UTC).replace(tzinfo=None)
