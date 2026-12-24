---
date: 2026-12-24
topic: GitHub workflows per area, a security scan, Python type checking and release steps
status: done
---
# GitHub workflows, type checking and releases

## Summary
The single check workflow became one per area, as in phsar. A daily scan looks for known vulnerabilities in the locked packages, mypy checks the Python types, and `/release` publishes a version.

## Decisions
- **One workflow per area.** The single one took about 20 seconds, so this isn't about speed. A failure now names the area, a change to a lesson won't run the backend tests, and each area has room to grow.
- **Personal data and headers have their own workflow without a path filter.** They concern every file.
- **mypy in strict mode, from now on.** Loosening it later is easy, tightening it later means hundreds of findings. Tests are exempt from spelling out types, but are still checked for wrong calls.
- **The newest git tag is the version.** `pyproject.toml` and `package.json` each had a number that nothing read and somebody would have forgotten.
- **Dependabot only for the actions.** The scan reports a vulnerable package. Weekly pull requests for every package would be noise for one person.
- **Not taken from phsar:** building images, the check of its database image, and the test for its commit gate. Monjin has none of these.
- **`.tool-versions` holds the versions of uv and bun for GitHub.** Before, it took the newest ones, which can differ from the ones used here. `setup.sh` checks only for bun 1.4, the first that can read the lock file.
- **New Python packages wait a week too**, as the frontend's already did.

## Gotchas
- osv-scanner writes absolute paths into its report, except below `/github/workspace`. Mounted anywhere else, its findings point to files GitHub doesn't know.
- Lines in one shell block don't stop each other. A failed personal-data check must be joined with `&&` to what it protects.
