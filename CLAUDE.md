# CLAUDE.md: Monjin

A local website for learning Japanese with the learner's own Anki vocabulary. README.md says what works and what is planned. This file is the map, the rules are in `.claude/rules/`.

## Map
```
backend/app/    routers, services, daos, models; anki/ = cleanup of card fields
backend/alembic/ migrations;  backend/tests/  fake_anki.py stands in for Anki
frontend/src/   routes/ pages; lib/api.ts requests to the backend; lib/anki.ts requests to Anki; lib/components/ui/ shadcn-svelte
content/        grammar points, their exercises and the word bank; backend/app/content.py reads and checks them
compose.yaml    the PostgreSQL database
compound-docs/  why things were decided: INDEX.md first
scripts/        start, setup and the checks
local/          PERSONAL, gitignored: backups and everything else that must never be committed
```

## Rules
| Rule | Loads when | Covers |
|---|---|---|
| `privacy.md` | always | what never enters the repo |
| `workflow.md` | always | how work is decided, committed and brought to `main`, how to write |
| `docs.md` | any `.md` | where a fact belongs |
| `backend.md` | backend files | layers, Anki, migrations, tests |
| `frontend.md` | frontend files | theme, components, Japanese input, phone layout |
| `content.md` | `content/` | Japanese teaching material |
| `ci.md` | `.github/` | GitHub workflows |

## Reviews
`/ship-block` says which reviewer runs before a commit, `/pr` which one runs over the whole branch.

| Agent in `.claude/agents/` | Looks for |
|---|---|
| `functional-suitability-reviewer` | wrong results, missing cases, tests that guard nothing |
| `security-reviewer` | one user reaching another's data, the login, other websites, injection, personal data in the repo |
| `reliability-reviewer` | lost learning data, silent failures, Anki closed |
| `performance-reviewer` | slowness with large collections and many users |
| `maintainability-reviewer` | broken layers, duplication, dead code |
| `flexibility-reviewer` | a fresh clone on another computer, other people's decks, phone later |
| `docs-ownership-reviewer` | the same fact in two places |
| `docs-decay-reviewer` | prose that goes stale |
| `japanese-content-reviewer` | wrong or unnatural Japanese |

## Commands
```bash
scripts/dev.sh --demo --reload                             # website with invented data, for development
cd backend && uv run alembic revision --autogenerate -m "what changes"
cd frontend && bunx shadcn-svelte@latest add <component>   # then: imports of #lib/utils.js → #lib/utils.ts
```
- Checks: step 1 of `/ship-block`.
- `uv` is in `~/.local/bin`, `bun` in `~/.bun/bin`, their versions in `.tool-versions`. A default port is repeated in every program that uses it: search for the number before changing one.
- `.github/workflows/`: one per area of the repo, and a daily scan for known vulnerabilities. `/pr` brings a branch to `main`, `/release` publishes a version.
- `.claude/launch.json` only opens a running website. Start `scripts/dev.sh` with the shell first.
