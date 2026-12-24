---
description: Where a fact belongs. Loaded when a markdown file is touched.
paths: "**/*.md"
---
# Where a fact belongs

Ask what breaks when it is missing:

| Without it, someone … | Home |
|---|---|
| can't install, start or use Monjin | `README.md` |
| can't find their way around the code | `CLAUDE.md` |
| writes code that breaks an invariant | `.claude/rules/<topic>.md` |
| doesn't understand one module | its docstring |
| reopens a decision that was settled | `compound-docs/` |
| has to work out a recurring procedure again | `.claude/skills/<name>/` |
| doesn't know what a reviewer looks for | `.claude/agents/<name>.md` |

- **Every fact has one home.** Everywhere else links to it. Explaining something and then linking to its owner is still a copy.
- If a fact fits no row, or two documents start to overlap, ask the user instead of inventing a new kind of document.
- A new rule, agent or skill gets its row in `CLAUDE.md`.
