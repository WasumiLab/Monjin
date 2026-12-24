---
description: Approval, commits, compound docs and how to write. Always loaded.
---
# Workflow

## Approval and commits
- Finish a step, run `/ship-block`, show the result and wait. After the user approves, commit and push to `main` without asking again.
- What a page looks like and how it behaves is the user's decision. Let them see it before it is committed.
- One coherent change per commit. Message: `<type>: <what changes>` in lowercase and imperative, with the reason in the body when it isn't obvious. Types: `feat`, `fix`, `docs`, `refactor`, `test`, `build`, `chore`.
- Never name parts of a plan ("phase 2", "step 3") in code, docs or commits. They mean nothing once the plan is gone.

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
