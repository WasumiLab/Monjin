---
date: 2026-12-24
topic: From one learner on one laptop to many users on a server
status: in progress
---
# Many users on one server

## Summary
Monjin will run on a server for several people. Users come before the grammar lessons, because every table added without an owner would have to be changed later.

## Decisions
- **One server for hundreds of users or more.** One copy per person was the alternative. It would have needed no accounts, but everyone would have had to run their own.
- **PostgreSQL replaces SQLite.** This reverses the choice in the [foundation](2026-12-24-foundation.md), which was made for one person and one file. SQLite lets only one connection write at a time and ties the app to one computer. The price: Docker has to run for development, and migrations and backups are rewritten.
- **Accounts by invitation only.** Each invite link works once. It keeps strangers and bots out and needs no mail server.
- **Monjin does not go online before accounts, their tests and HTTPS are in place.**

- **The database lives in a Docker volume, not in `local/`.** A folder shared with the container was the alternative. On Linux its files would belong to a user of the container.
- **One new first migration for PostgreSQL.** The old one only ever ran on SQLite. Carrying it along would have kept its workarounds.
- **Host and password of the database are fixed, only the port can be changed.** A setting for the whole address was the alternative. Backups go through the container, so with another server they would save the wrong database without a message. A real server needs its own way for backups anyway.
- **PostgreSQL's built-in sort order, not the operating system's.** An image update can change the latter, which damages text indexes silently.
- **GitHub starts the same `compose.yaml` as a laptop.** A service in the workflow would repeat version and settings.

- **An empty database next to existing backups stops the start.** Docker can lose the volume, for example in a reset. Starting anyway would fill the folder with copies of an empty database until the real backups are gone.
- **Restoring is a command, not steps in the README.** Followed a second time, the steps would have mixed a backup into the live database.
- **Data from the SQLite version isn't converted by the update.** It has no owner yet. The file stays, and the start says so.

## Gotchas
- PostgreSQL refuses a text of more than about 2,700 bytes in an index. One long note would have stopped every sync, so the word is in none.
- PostgreSQL's own refusals and a lost connection both arrive as SQLAlchemy's `OperationalError`. Only the second one has no code.

## Open
- How a user's Anki words reach the server. The server can't reach AnkiConnect on their laptop.
- Whether a copy on a laptop needs a login too.
- Where the server runs.
