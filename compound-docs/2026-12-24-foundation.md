---
date: 2026-12-24
topic: The website's foundation, the Anki sync, the learner profile and the review setup
status: done
---
# Foundation, Anki sync and profile

## Summary
Monjin starts as a local website that reads vocabulary from Anki and asks where the learner stands. Grammar, reading and chat build on both.

## Decisions
- **Grammar, then reading, then chat.** The first learner knows words but no grammar. Reading and chatting both need it.
- **No LLM API.** It would need a key and cost money per message, and the learner already has a Claude plan.
- **No romaji input of our own.** Every system has a Japanese keyboard that converts romaji to kana and kanji, and it works in all apps. Building one would have needed a kanji dictionary with ranking and would still have been worse. What stays is handling Enter correctly while a kanji is being confirmed.
- **Chat through a Claude plugin, not in the website.** Calling the Claude program from the website was the alternative. Anthropic's rules allow a person's own login but say nothing about an open-source app calling it, and a plugin is clearly allowed. ChatGPT is left out for now: it can't reach a server on a laptop.
- **SQLite, not phsar's PostgreSQL.** One person, one file, no Docker. The price: Alembic has to rebuild a table for most column changes.
- **AnkiConnect, not reading Anki's database file.** The file is locked while Anki runs and its format changes between versions.
- **AnkiConnect moves to port 8775.** Its default 8765 is used by other local tools too, and then only one of them starts.
- **A word is as well known as its best card.** Taking the weakest card was the alternative. For reading, knowing a word in one direction is enough, and a new reverse card would have turned a mature word into a new one.
- **An empty deck is an error.** A renamed deck looks exactly like an empty one, so treating it as "all words deleted" would have wiped the list.
- **Self-rating and test results are stored apart.** The difference between them is useful later, and a test shouldn't overwrite what someone said about themself.
- **PolyForm Noncommercial, the licence phsar has.** It allows taking code from phsar. MIT would not have.
- **phsar's reviewers were rewritten, not copied.** Their checklists are for a server with many users. Here they aim at lost learning data, other websites reaching the local server, personal data in a public repository, and Japanese the learner can't check. The confidence scale and the calibration of the two docs reviewers stay.
- **No hook that blocks unreviewed commits**, which phsar has. It needs its own test suite because it fails silently, and here every commit is shown to the user anyway. The personal-data hook is the one that has to hold.

- **Migrations run in one transaction, and the website doesn't start on an outdated database.** Python's SQLite driver would otherwise leave a failed migration half applied, and every later start would trip over it.
- **The backend restarts on code changes only with `--reload`.** The watching process stays alive when the backend can't start, so the website ran without one and nobody was told why.
- **The personal-data check is a Python script with its own tests.** A shell version came first. It said "passed" for text in another encoding, `Ü` in its two Unicode forms, renamed database copies, Anki's text exports and lines with `#` in commit messages. Each fix made it harder to read, and a gap shows no other symptom.
- **The check also looks at the author of a commit.** The address in the global git settings is easily a work address, and in a public repository it stays visible for good.

## Gotchas
- AnkiConnect's `cardsInfo` renders question and answer of every card unless `fields` lists what is wanted. On a deck of 12,000 cards that halved the reading time, to about 4 seconds.
- In Anki's furigana notation the bracket covers everything since the last space (`お茶[おちゃ]`), but many cards write `お茶[ちゃ]`. Both have to give おちゃ.
- A test client that shares one database session between requests can't notice a missing commit.
- git removes `#` lines from a commit message only when it was written in an editor, not with `-m`.
- shadcn-svelte writes imports as `#lib/utils.js`, which don't resolve here. They have to end in `.ts`.
- shadcn's components style `data-checked`, bits-ui sets `data-state="checked"`. `app.css` maps one to the other.
- An unquoted colon in the header of an agent or rule makes Claude Code ignore the file without a message. `scripts/check-frontmatter.py` finds it.
- TypeScript 7 was not tried with svelte-check. The project stays on 6, as phsar does.
- The Claude app can't start a shell script inside Documents (macOS privacy protection), so its preview can only open a website that already runs.

## Open
- Confirming a kanji with Enter is covered by a test, not tried with a real Japanese keyboard.
- `reps`, `lapses` and a mapping's creation date are stored but not used yet. They are kept for choosing exercise words.
- The setup was not tried on Linux.
