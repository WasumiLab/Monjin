---
description: What every GitHub workflow has to keep. Loaded when .github/ is touched.
paths: ".github/**"
---
# GitHub workflows

- **One workflow per area.** A new part of the repo gets its own, or a place in the one that owns it.
- **On a push, `paths:` limits a workflow to its area. On a pull request nothing does.** A skipped check never reports a result, and once it is required it blocks the merge for good. Only a check that is never required may filter both, like the security scan.
- **A test that reads a file of another area** needs that file in its workflow's `paths:`.
- **Actions are pinned by commit**, with the version as a comment, and images by digest. A tag can be moved to other code. Versions of uv and bun come from `.tool-versions`.
- **`permissions:` is `contents: read`.** A job that needs more gets it for itself alone.
- **Every checkout sets `persist-credentials: false`.**
- **Text from an event** (branch, title, tag, input) reaches a script through `env:`, never as `${{ }}` inside `run:`. It would be pasted in as code.
- **A schedule runs off the hour**, because GitHub delays or drops runs at minute 0. It also stops schedules after 60 days without activity in the repo.
