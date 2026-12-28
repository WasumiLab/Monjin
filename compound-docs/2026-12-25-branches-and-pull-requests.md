---
date: 2026-12-25
topic: Branches, pull requests and when each reviewer runs
status: done
---
# Branches and pull requests

## Summary
Monjin was built directly on `main`. Now that it is public and has a first release, `main` holds finished versions only. The way there follows phsar.

## Decisions
- **One branch per release, not one per topic.** With one per topic, `main` would hold work between two versions that nobody has released. The price: a large topic keeps its branch open for long, so releases have to stay small.
- **Merged, not squashed.** The commit messages carry the reasons and the breaking changes.
- **Reliability, performance, maintainability and flexibility are reviewed once per branch.** Before, all six reviewers ran at every larger step. Function and security still see every commit. Sync, database and migrations also keep reliability and performance at every commit, because a mistake there costs learning data.
- **One yes for opening and merging.** phsar asks for each. Everything there is to decide is shown before the pull request is opened, and the checks decide the rest.
- **Pushing to a branch needs no question.** phsar stops after every commit, because pushing starts its checks and it tags first. Here a push to a branch starts no checks and changes nothing on `main`. It is public all the same, so the personal-data check runs at every commit.
- **Not taken from phsar:** a skill for review comments, because nobody else reviews here yet. The rule to keep the server's address out of the repository, because there is no server yet.

## Open
- GitHub doesn't refuse a direct push to `main`. Only the owner of the repository can turn that on.
