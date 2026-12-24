---
name: ship-block
description: Check, review and document the uncommitted work, then show it to the user and stop. Run before every commit, or when the user says /ship-block.
---
# /ship-block

## 1. Checks
Run what applies and fix what fails:
```
docker compose up -d --wait
(cd backend && uv run ruff check . ../scripts && uv run ruff format --check . ../scripts && uv run mypy && uv run pytest -q -n 4)
(cd frontend && bun run check && bun run test && bun run build)
(cd backend && uv run python ../scripts/check-frontmatter.py)   # when .claude/ or compound-docs/ changed
```
If a page changed, look at it with `scripts/dev.sh --demo`, at laptop width and at 375 px.

## 2. Review the code
Write the diff, new files included, to a file in the scratch folder:
```
git add -AN && git diff HEAD > <diff path>
```
Launch the reviewers in one message so they run side by side:

| Change | Reviewers |
|---|---|
| any code | `functional-suitability`, `security` |
| a new feature or a restructuring | also `reliability`, `performance`, `maintainability`, `flexibility` |
| sync, database, migrations | also `reliability`, `performance` |
| scripts, settings, dependencies, layout | also `reliability`, `flexibility` |
| `content/` | `japanese-content`, always |

Use the agent type `<name>-reviewer`. A session that started before the file existed doesn't know the type: launch an `Explore` agent on the model named in the file instead, and tell it to read `.claude/agents/<name>-reviewer.md` and follow it. Give each one the diff path, the repo path and one sentence about the change. Don't summarise the rubric or hint at findings.

## 3. Handle the findings
Check each against the code. Then fix it, or skip it with a reason. If a fix changes something the user decided, ask first. After fixes beyond wording, repeat step 1 and let the reviewer that raised it look again.

## 4. Document
Update the docs whose facts changed (`docs.md`), and the compound doc where the work needs one. Then launch `docs-ownership-reviewer` and `docs-decay-reviewer` on the prose and handle their findings the same way.

## 5. Show and stop
Tell the user what changed, what the reviewers found, what was fixed and what was skipped and why. Name what wasn't tested. Propose the commit message and wait.
