---
name: release
description: Publish a new version of Monjin on GitHub, with a tag and release notes. Only when the user asks for it.
disable-model-invocation: true
---

# /release

The newest git tag is Monjin's version. No file repeats it.

## 1. Is it ready?
```
git fetch --tags && git status -sb && git tag --sort=-v:refname | head -3
gh run list --commit "$(git rev-parse HEAD)"
```
Stop if something is uncommitted or unpushed, if the branch isn't `main`, or if a check failed or still runs. An area without changes has no run for this commit: look at its last one on `main`.

## 2. Which version?
The titles of the commits since the last tag name it (`git log --oneline <tag>..HEAD`; for the first release, all). Check that it still fits what they contain:
- **minor** (v0.1.0 → v0.2.0): something new for the learner, or a database update.
- **patch** (v0.2.0 → v0.2.1): only fixes and upkeep.
- **v1.0.0** is the user's decision.

An argument given with the command wins.

## 3. Release notes
For someone who uses Monjin, not for who builds it. Group by what they notice, not by commit. Leave out empty sections and changes to checks, rules or skills.
```
<one sentence: what this version is about>

### New
### Fixed
### Before you update
<only if they have to do something>

**All changes:** https://github.com/WasumiLab/Monjin/compare/<old>...<new>
```
The first release has no older version to compare with: leave out the last line.

## 4. Ask
Show version and notes, and wait for a clear yes.

## 5. Publish
Tags and release notes pass no git hook, so the personal-data check comes first. Keep it one command: a failed check must stop the rest.
```
.githooks/check && .githooks/check --message <notes file> \
  && git tag -a <version> -m "<version>" && git push origin <version> \
  && gh release create <version> --verify-tag --title "<version>" --notes-file <notes file>
```
Give the user the link.

$ARGUMENTS
