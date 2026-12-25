---
description: What is personal and may never enter this public repository. Always loaded; overrides every other rule.
---
# Privacy

The repository is public. Whatever is pushed once must be treated as published for good.

- **Personal data lives in the database and in `local/` only.** The database is in a Docker volume, outside the repository. Files made from it, such as backups, exports and logs, go to `local/`.
- **Never in a commit, commit message, issue or screenshot:** the learner's name, employer, email address, vocabulary list, profile answers or results, and paths with a user name (`/Users/…`).
- **Tests, demos and docs use invented data** (`backend/tests/fake_anki.py`). Never copy a real card into a test. Anki decks can also be someone else's copyrighted work.
- Look at the website with `scripts/dev.sh --demo` when a screenshot or example is needed.
- Git hooks run `scripts/check_sensitive.py` on files, commit messages and the author. Never bypass it. If it is wrong, fix it and add a case to `scripts/test_check_sensitive.py`.
- **Text that no git hook sees**, such as pull requests, tags, release notes and issues, goes through `.githooks/check --message <file>` first, joined with `&&` to the command that publishes it.
- **Other people's data is as personal as the learner's.** An admin sees names and dates of accounts, never what someone learns.
- Both servers listen on `127.0.0.1`. Opening them to a network needs https first, or passwords cross it unprotected.
