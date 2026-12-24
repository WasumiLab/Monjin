---
description: Backend invariants. Loaded for backend files.
paths: "backend/**"
---
# Backend

- **Layers go one way:** routers → services → daos → models. SQL is in daos, decisions are in services. A read without logic may go from router to dao.
- **Expected errors extend `MonjinError`** with a message the learner can act on.
- **Anki is read-only.** Never add an action to `READ_ACTIONS` (`anki/client.py`) that changes something in Anki.
- **A sync reads everything first, then writes in one transaction.** A deck without cards or without a single word is an error, never a reason to delete words.
- **Self-rating and measured skill stay apart:** `profile` holds what the learner says, `assessment` what was tested. Neither overwrites the other.
- **Times are in UTC and carry their zone:** use `utcnow` (`core/time.py`). Python refuses to compare them with a time that has none.
- **Every schema change is an Alembic migration.** `test_migrations_match_the_models` fails without one. A migration that changes an existing table also needs a test that upgrades filled tables without losing rows (`filled_at` in `tests/test_app.py`: rows first, then the new migration). Never edit a migration that was pushed.
- **PostgreSQL refuses a text with a NUL character (`\0`).** Remove it from everything that comes from Anki or from a search field.
- **Text from Anki is in no index.** PostgreSQL refuses a long one there, and a single such note would stop every sync.
- **Tests get their database from `tests/conftest.py`**, never from the settings. `migrations.drop` only accepts names that begin like an entry of `THROWAWAY`. The one other drop is the half-restored copy in `core/backups.py`.
- `backend/app/schemas/` and `frontend/src/lib/types.ts` describe the same data: change both.
- **No LLM API and no API keys.** What needs a language model goes through the Claude plugin.
