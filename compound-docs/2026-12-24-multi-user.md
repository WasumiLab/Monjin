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
- **Monjin does not go online before accounts and their tests are in place**, and what stands under "Open".

- **The database lives in a Docker volume, not in `local/`.** A folder shared with the container was the alternative. On Linux its files would belong to a user of the container.
- **One new first migration for PostgreSQL.** The old one only ever ran on SQLite. Carrying it along would have kept its workarounds.
- **Host and password of the database are fixed, only the port can be changed.** A setting for the whole address was the alternative. Backups go through the container, so with another server they would save the wrong database without a message. A real server needs its own way for backups anyway.
- **PostgreSQL's built-in sort order, not the operating system's.** An image update can change the latter, which damages text indexes silently.
- **GitHub starts the same `compose.yaml` as a laptop.** A service in the workflow would repeat version and settings.

- **An empty database next to existing backups stops the start.** Docker can lose the volume, for example in a reset. Starting anyway would fill the folder with copies of an empty database until the real backups are gone.
- **Restoring is a command, not steps in the README.** Followed a second time, the steps would have mixed a backup into the live database.
- **Data from the SQLite version isn't carried over.** An import script was built and tested, then dropped: only the first learner had such a file, and starting anew was fine.
- **The session is a random value in an HttpOnly cookie and a table, not a token in localStorage.** A script that gets into a page can't read the cookie, and a login can be ended on the server.
- **A cookie means a login can only be ended by the server.** So signing out without a connection hides the page, leaves a note in localStorage and is finished later. The note names the login. The server ends only that one, so a late sign-out can't hit a newer login. The browser also remembers its newest login: a tab opened before it would otherwise sign out nothing and still say so.
- **Every request names the account of its page.** Tabs share the cookie, and without the name, a tab opened for one account would save into another one that signed in elsewhere.
- **The cookie's value changes only with a new password.** Changing it at each visit is the common advice, but tabs would overtake each other and be signed out. After a new password it has to change, or a copy of the cookie would stay signed in.
- **A laptop copy has the same login as a server.** Two ways in would have to be tested twice, and the open one could end up on a server.
- **No email.** An admin creates a reset link. If the only admin forgets the password, a command in the terminal creates one.
- **The password is asked again** before a new password, a reset link or an invitation for an admin. Otherwise a script in an open page could take over accounts.
- **One helper filters by owner**, so that a test can take it away. PostgreSQL's row-level security was the alternative: it guards even a forgotten filter, but needs a second database role and a setting on every connection.
- **The sync locks only while it writes.** A lock during the reading would hold a database connection for minutes. Before writing, it compares the decks and the last sync instead.
- **Only an admin reaches Anki for now**, because it is the one on the backend's computer.

## Gotchas
- FastAPI keeps a request's database connection until its answer is checked, and it checks in another thread. With 25 home pages at the same moment, all threads waited for connections, and all connections for threads. Nothing moved for 30 seconds. A larger pool only moves the limit. The connection now goes back when the endpoint returns.
- Alembic neither writes nor notices a changed primary key. `profile` would have ended up without one.
- A test that only checks "nobody sees the other's data" passes when a filter is missing but the case is too weak. One case wrote the same values that the other user already had. Taking each filter away in turn found it.
- Cookies ignore the port. Any other program on `127.0.0.1` gets Monjin's cookie from the browser, and a page it serves counts as the same site. The check of the origin stops its requests, but not the program itself.
- With a policy against foreign scripts, browser tools that inject their own can't read the page either.
- PostgreSQL refuses a text of more than about 2,700 bytes in an index. One long note would have stopped every sync, so the word is in none.
- PostgreSQL's own refusals and a lost connection both arrive as SQLAlchemy's `OperationalError`. Only the second one has no code.

## Open
- How a user's Anki words reach the server. The server can't reach AnkiConnect on their laptop.
- Where the server runs.
- Needed before going online: a limit on attempts to sign in, join and reset, which depends on the proxy in front. Export and deletion of an account. A privacy notice. HTTPS. Backups on the server. `frame-ancestors` as a header, because the built page can't carry it.
