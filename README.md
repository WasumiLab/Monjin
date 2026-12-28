# Monjin 門人

[![Repository](https://github.com/WasumiLab/Monjin/actions/workflows/repository.yml/badge.svg?branch=main)](https://github.com/WasumiLab/Monjin/actions/workflows/repository.yml)
[![Backend](https://github.com/WasumiLab/Monjin/actions/workflows/backend.yml/badge.svg?branch=main)](https://github.com/WasumiLab/Monjin/actions/workflows/backend.yml)
[![Frontend](https://github.com/WasumiLab/Monjin/actions/workflows/frontend.yml/badge.svg?branch=main)](https://github.com/WasumiLab/Monjin/actions/workflows/frontend.yml)
[![Security scan](https://github.com/WasumiLab/Monjin/actions/workflows/security-scan.yml/badge.svg?branch=main)](https://github.com/WasumiLab/Monjin/actions/workflows/security-scan.yml)

Monjin (門人, "pupil") is a website for learning to read and write Japanese with the words you already learn in Anki. It runs on your own computer, and your data stays there.

**Works today**
- Reads your vocabulary and how well you know each word from Anki, through [AnkiConnect](https://ankiweb.net/shared/info/2055492159). It never edits your cards. If you switch it on, it starts Anki's own sync with AnkiWeb first.
- A profile from a short questionnaire and a kana check.
- Grammar lessons from zero: a short explanation, then exercises that prefer the words you know from Anki. A finished part earns a hanamaru, the flower that teachers in Japan draw on good schoolwork.
- Accounts by invitation. Everyone syncs with the Anki on their own computer, and nobody sees the words or results of anyone else.

**Planned, in this order**
1. More grammar, and a daily review that brings exercises back before you forget them
2. Short texts at your level, with furigana and word lookup
3. A Claude plugin for chatting in Japanese at your level
4. Use on a phone

## Start

You need git, [uv](https://docs.astral.sh/uv/), [bun](https://bun.sh) 1.4 or newer, and [Docker](https://docs.docker.com/get-started/get-docker/), which runs the database and has to be open. Tested on macOS.

```bash
git clone https://github.com/WasumiLab/Monjin.git && cd Monjin
```

```bash
scripts/setup.sh
```

```bash
scripts/dev.sh
```

The first start prints a link that creates your account. It works once, and the account is an admin: it can invite others on the Account page. After that, Monjin is at http://127.0.0.1:8771. To look around without Anki, run `scripts/dev.sh --demo`, which starts without accounts each time. Ctrl+C stops Monjin. The database keeps running in Docker until you run `docker compose stop`.

## Connect Anki

1. Install [Anki](https://apps.ankiweb.net) on the computer where you open Monjin and sync it.
2. Tools → Add-ons → Get Add-ons, code `2055492159`.
3. Select AnkiConnect, press Config and set `"webBindPort": 8775`. Monjin doesn't use the default 8765, because other local tools do. For another port, enter it on Monjin's Anki page.
4. Restart Anki and leave it open while you sync.

## Type Japanese

Monjin has no keyboard of its own: your system has one. On a Mac, open System Settings → Keyboard → Input Sources → Edit and add **Japanese – Romaji**. Type `taberu`, press space to choose 食べる, then Enter.

## Your data

Your data is in a PostgreSQL database that Docker keeps on this computer, outside the repository. `docker compose down --volumes` would delete it. Its backups are in `local/`, which git ignores. A check before every commit blocks personal data and secrets. It only knows your name or employer if you add them to `local/.sensitive-terms`. Monjin only answers requests from your own computer. Don't open its ports to a network: without https, passwords would cross it unprotected.

**Go back to a backup:** `scripts/dev.sh` keeps the most recent copies in `local/backups/`, one per day and one before each database update. Stop Monjin with Ctrl+C, leave Docker running and name the file:

```bash
(cd backend && uv run python -m app.core.backups <file>)
```

The database from before is kept under another name, which the command tells you.

**Forgot your password?** An admin can create a link for a new one on the Account page. If no admin can sign in, create it in the terminal, while Monjin runs. With another port for the website, set the same `MONJIN_FRONTEND_PORT` as for `scripts/dev.sh`:

```bash
(cd backend && uv run python -m app.account_links <name>)
```

## Licence

[PolyForm Noncommercial 1.0.0](LICENSE): you may use, change and share Monjin for any noncommercial purpose. [NOTICE.md](NOTICE.md) lists the work of others it builds on.
