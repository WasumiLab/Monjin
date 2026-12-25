---
description: How work is decided, committed and brought to main, and how to write. Always loaded.
---
# Workflow

## Decisions
- **Design decisions are the user's, before any code.** Show the options with what each one costs, and ask until the answers raise no new question. A recommendation goes with an option, never in place of the question. Where one way is clearly usual and easy to change later, take it and say so.
- **Recommend what leaves less to redo later**, even when it costs more now.

## Branches
- **`main` is always a stable version.** Never commit or push to it directly.
- **One branch per release**, from the newest `main` and named after it: `v0.2.0-grammar-lessons`. Keep releases small, or the branch stays open for too long.
- An urgent fix gets a patch release of its own from `main`. The open branch then merges `main`.
- Upkeep that changes nothing for the learner, such as these rules, may go to `main` without a release: `docs/work-in-branches`.
- **A branch reaches `main` through `/pr`**, when every check is green and the user says so. Don't squash: the commit messages would be lost.

## Approval and commits
- Finish a step, run `/ship-block`, show the result and wait. After the user approves, commit and push to the branch without asking again. Only then start the next step, or changes get mixed that belong apart.
- What a page looks like and how it behaves is the user's decision. Let them see it before it is committed.
- One coherent change per commit.
- Never name parts of a plan ("phase 2", "step 3") in code, docs or commits. They mean nothing once the plan is gone.

## Commit messages
```
<type>(v<version>): <what changes>

<why, when it isn't obvious>

- <what changed, one point each>

BREAKING CHANGE: <what someone has to do or loses when updating>

Review-rounds: code N, prose N, visual N
<attribution>
```
- **Title:** lowercase, imperative, no full stop, about 50 characters. Types: `feat`, `fix`, `docs`, `refactor`, `test`, `build`, `chore`.
- **Version:** the release the work ships in, as in the branch's name. Without one there, the one after the newest git tag. `/release` says how to choose it.
- **Breaking:** a `!` before the colon, and the paragraph. Leave both out otherwise.
- **Review-rounds** counts the passes of the code reviewers, of the docs reviewers, and the looks at the pages. It stands directly above the attribution, or git doesn't read it as a trailer. A commit without reviewers has none.

## Compound docs
- Work with real decisions gets a doc in `compound-docs/`, from `TEMPLATE.md`, listed in `INDEX.md`. A small fix doesn't.
- During longer work, note decisions and dead ends in it right away with `status: in progress`. `/pr` rewrites it into its final form.
- Once `done` it is frozen: later work gets its own doc.
- Look in the index before changing something that was decided before.

## Authoring style
For docs, docstrings and comments, except `compound-docs/`:
- **Give the reason, not the mechanics.** A comment says why the code is like this when that isn't obvious.
- **Present tense, no history.** State what is true and what it prevents. Check added lines for `was`, `were`, `used to`, `previously`, `replaced`, `no longer`.
- **No facts that go stale:** no counts, no lists of members, no measurements. Name the property that defines the set.
- **Mark a guess as a guess** and say what it is based on.
