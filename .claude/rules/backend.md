---
description: Backend invariants. Loaded for backend files.
paths: "backend/**"
---
# Backend

- **Layers go one way:** routers → services → daos → models. SQL is in daos, decisions are in services. A read without logic may go from router to dao.
- **Expected errors extend `MonjinError`** with a message the learner can act on.
- **Every row has an owner.** A new table inherits `Owned` (`models/account.py`), its dao functions take `user_id` and filter through `owner.owned_by`. The user comes from `User` in `routers/access.py`, never from the request. Someone else's id answers like one that doesn't exist.
- **Every endpoint needs a login**, unless it is in `auth.open_router`. A new one gets a case in `tests/test_isolation.py`, and its router uses `route_class=Route`.
- **Secrets are stored as hashes only**, and links carry them after `#`.
- **Don't wait with a database connection in hand**, for an upload or for a password check: end the transaction first.
- **An endpoint that takes a lot of data reads its body itself** (`_read` in `routers/anki.py`), with a limit and after the login. Lists in its schema end at the first mistake (`FailFast`).
- **A sync writes in one transaction, after the page has read everything.** A deck without cards or without a single word is an error, never a reason to delete words.
- **Self-rating and measured skill stay apart:** `profile` holds what the learner says, `assessment` what was tested. Neither overwrites the other.
- **Times are in UTC and carry their zone:** use `utcnow` (`core/time.py`). Python refuses to compare them with a time that has none.
- **Every schema change is an Alembic migration.** `test_migrations_match_the_models` fails without one. A migration that changes an existing table also needs a test that upgrades filled tables without losing rows (`filled_at` in `tests/test_app.py`: rows first, then the new migration). Alembic neither writes nor notices a changed primary key: add it by hand. Never edit a migration that was pushed.
- **PostgreSQL refuses a text with a NUL character (`\0`).** Remove it from everything that comes from Anki or from a search field.
- **Text from Anki is in no index, unless its length is limited** (`AnkiName` in `schemas/anki.py`). PostgreSQL refuses a long one there, and a single such note would stop every sync.
- **Tests get their database from `tests/conftest.py`**, never from the settings. `migrations.drop` only accepts names that begin like an entry of `THROWAWAY`. The one other drop is the half-restored copy in `core/backups.py`.
- `backend/app/schemas/` and `frontend/src/lib/types.ts` describe the same data: change both.
- **No LLM API and no API keys.** What needs a language model goes through the Claude plugin.
