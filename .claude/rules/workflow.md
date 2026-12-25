---
description: Approval, commits, compound docs and how to write. Always loaded.
---
# Workflow

## Branches
- **`main` is always a stable version.** Never commit or push to it directly.
- Each piece of work gets a branch from the newest `main`, named after its commit type: `feat/grammar-lessons`, `fix/sync-timeout`.
- It reaches `main` through a pull request, merged when every check is green and the user says so. Don't squash: the commit messages would be lost.

## Approval and commits
- Finish a step, run `/ship-block`, show the result and wait. After the user approves, commit and push to the branch without asking again.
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
- **Version:** the release the work ships in, so the one after the newest git tag. `/release` says how to choose it.
- **Breaking:** a `!` before the colon, and the paragraph. Leave both out otherwise.
- **Review-rounds** counts the passes of the code reviewers, of the docs reviewers, and the looks at the pages. It stands directly above the attribution, or git doesn't read it as a trailer. A commit without reviewers has none.

## Compound docs
- Work with real decisions gets a doc in `compound-docs/`, from `TEMPLATE.md`, listed in `INDEX.md`. A small fix doesn't.
- During longer work, note decisions and dead ends in it right away with `status: in progress`. `/ship-block` rewrites it into its final form.
- Once `done` it is frozen: later work gets its own doc.
- Look in the index before changing something that was decided before.

## Authoring style
For docs, docstrings and comments, except `compound-docs/`:
- **Give the reason, not the mechanics.** A comment says why the code is like this when that isn't obvious.
- **Present tense, no history.** State what is true and what it prevents. Check added lines for `was`, `were`, `used to`, `previously`, `replaced`, `no longer`.
- **No facts that go stale:** no counts, no lists of members, no measurements. Name the property that defines the set.
- **Mark a guess as a guess** and say what it is based on.
