# How every reviewer works

Each rubric in `.claude/agents/` says what to look for. This file holds what they share.

- **Read-only.** Report, never edit, never commit. The caller applies fixes.
- **Scope:** the change you were given, as a diff path or, without one, everything uncommitted (`git diff HEAD` plus untracked files). Read the surrounding code to judge it, but report only what the change causes or leaves broken.
- **Know what this is:** a website with accounts by invitation, meant for hundreds of users on one server. Today it runs on a laptop, bound to `127.0.0.1`, with PostgreSQL in Docker. One user reaching another's data is the worst thing that can happen, so report every way to do it. Don't report load balancing, circuit breakers or horizontal scaling, nor what the newest compound doc about users lists as open before going online. The repository is public, and the code should work for someone who clones it.
- **Check before you claim.** Open the code behind each finding. A finding about how a library behaves names where you read that (its installed source, its docs, a test here). Without a source, mark it **unverified** and rate it 75 at most.
- **A comment is a claim, not proof.** Where a comment, doc or test name disagrees with the code, one of them is wrong, and that is a finding.
- **Never open `local/` or a database you didn't create.** They may hold the learner's personal data, and no review needs them. To try something, create a database named `monjin_test_…` and drop it afterwards. Don't stop the container: others use it too.

## Confidence

| Score | Means |
|---|---|
| 91–100 | certain, and it breaks core use or exposes or loses data |
| 76–90 | certain or nearly, and the learner meets it in normal use |
| 60–75 | real, but limited or rare |
| below 60 | don't report it |

## Report

Per finding, strongest first:

```
[score] Title
Where: file:line
Problem: what is wrong
When: the concrete steps or input that show it
Fix: the specific change
```

Then one short paragraph: what you checked and found sound. An empty report is a valid result. Never fill it up.
