---
name: pr
description: Bring a finished branch to main. All checks, a review of the whole branch, the compound doc in its final form, then a pull request. Only when the user says the branch is finished, or /pr.
argument-hint: [title]
---
# /pr

Runs once per branch, for what only shows when all of its commits are seen together.

## 1. What is in the branch?
```
git fetch && git status --short
git log --oneline --no-merges origin/main..HEAD && git diff --stat origin/main...HEAD
git log --oneline HEAD..origin/main   # any line: main has moved on
```
- Something uncommitted goes through `/ship-block` first.
- If `main` has moved on, merge `origin/main` into the branch, so that what is checked is what `main` will be.

## 2. Checks
Everything in step 1 of `/ship-block`, whatever the branch changed.

## 3. Review the branch
Write the diff to a file in the scratch folder: `git diff origin/main...HEAD > <diff path>`. Launch `reliability`, `performance`, `maintainability` and `flexibility` side by side, as step 2 of `/ship-block` describes. A branch without code needs none of them.

Handle the findings as step 3 of `/ship-block` says. The fixes are new work: they go through `/ship-block` and get their own commit.

## 4. Compound doc
If the branch has one, rewrite it into the form of `compound-docs/TEMPLATE.md` instead of adding to it, and drop the order in which it happened. Set `status: done` and let `/ship-block` review it.

## 5. Show and stop
Show the user the title and text of the pull request. The text says everything they need for their decision. Leave out what is empty, and test results: GitHub shows the checks.
```
<one or two sentences: what changes for the learner, and why>

- <what matters, one point each>

### Before you update
<only if someone has to do something, such as a new setting>

### Review
<what the reviewers found and what was fixed; what was skipped and why; what wasn't tested>
Decisions: <link to the compound doc>

<attribution>
```
The title is version and topic, like the branch: `v0.2.0: grammar lessons`. Then wait. The yes covers opening it and merging it once every check is green. If anything but a check changes after it, ask again.

## 6. Open and merge
```
.githooks/check --message <title file> && .githooks/check --message <text file> \
  && git push -u origin HEAD \
  && gh pr create --base main --title "$(cat <title file>)" --body-file <text file>
```
Then merge in one command, in the background, so that nothing but green checks leads to it:
```
gh pr checks --watch && gh pr merge --merge
```
- It also stops when no check has started yet: run it again. A red check is fixed in the branch, never merged over.
- Afterwards remove the worktree, if the branch had one, and the branch here and on GitHub.

Then offer `/release`, if the branch was one.

$ARGUMENTS
