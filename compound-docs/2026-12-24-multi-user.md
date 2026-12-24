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

## Open
- How a user's Anki words reach the server. The server can't reach AnkiConnect on their laptop.
- Whether a copy on a laptop needs a login too.
- Where the server runs.
