"""Tests the personal-data check through real commits in a throwaway repository.

A gap in that check has no other symptom: it says "passed". Every gap found gets a case here.
"""

import subprocess
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parent
AT = "@"  # so this file passes the check itself
MAIL = f"me{AT}private-mail.de"
TERM = "Müllerfirma"


def run(repo: Path, *cmd: str, **kw):
    return subprocess.run(cmd, cwd=repo, capture_output=True, text=True, **kw)


@pytest.fixture
def repo(tmp_path, monkeypatch):
    monkeypatch.delenv("CI", raising=False)
    for name in ("GIT_CONFIG_GLOBAL", "GIT_CONFIG_SYSTEM"):
        monkeypatch.setenv(name, "/dev/null")
    root = tmp_path / "repo"
    (root / "local").mkdir(parents=True)
    (root / "local/.sensitive-terms").write_text(f"# comment\r\n{TERM} \r\n田中\n", "utf-8")
    for args in (
        ["init", "-q", "-b", "main"],
        ["config", "user.name", "Test"],
        ["config", "user.email", f"1+test{AT}users.noreply.github.com"],
        ["config", "core.hooksPath", str(SCRIPTS.parent / ".githooks")],
    ):
        run(root, "git", *args, check=True)
    return root


def commit(repo: Path, path: str = "a.md", data: str | bytes = "harmless", message: str = "change"):
    file = repo / path
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_bytes(data.encode() if isinstance(data, str) else data)
    run(repo, "git", "add", "-f", "--", path, check=True)
    return run(repo, "git", "commit", "-m", message)


@pytest.mark.parametrize(
    ("path", "data"),
    [
        ("a.md", "harmless"),
        ("a.md", f"noreply{AT}anthropic.com and t{AT}example.com and 1+n{AT}users.noreply.github.com"),
        ("backend/.env.example", "# MONJIN_PUBLIC_URL="),
        ("icon.png", b"\x89PNG\r\n\x1a\n\x00\xff\xfe\x00"),
    ],
)
def test_allowed(repo, path, data):
    result = commit(repo, path, data)
    assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.parametrize(
    ("path", "data", "reason"),
    [
        ("a.md", MAIL, "email address"),
        ("a.svelte", f"<a>{MAIL}</a>", "email address"),
        ("a.txt", b"caf\xe9 " + MAIL.encode(), "email address"),
        ("a.txt", MAIL.encode("utf-16"), "email address"),
        ("a.txt", MAIL.encode("utf-16-le") + b"\xff\xff", "email address"),
        ("a.md", "/Use" + "rs/someone/x", "user name"),
        ("a.ts", "gh" + "p_" + "a" * 30, "token"),
        ("a.md", "bei MÜLLERFIRMA", "term"),
        ("a.md", "Mu\u0308llerfirma", "term"),
        ("a.txt", TERM.encode("latin-1"), "term"),
        ("a.txt", TERM.upper().encode() + b" \xe9", "term"),
        ("a.txt", "田中".encode("utf-16"), "term"),
        ("a.txt", "田中".encode("shift_jis"), "term"),
        (f"{TERM}.md", "x", "file name"),
        ("scripts/check_sensitive.py", f"# {TERM}", "term"),
        ("local/x.txt", "x", "kind of file"),
        ("x.db", "x", "kind of file"),
        ("monjin.db.bak", "x", "kind of file"),
        ("deck.APKG", "x", "kind of file"),
        ("words.csv", "x", "kind of file"),
        ("local.zip", "x", "kind of file"),
        ("backend/.env", "x", "kind of file"),
        ("notes.bin", b"SQLite format 3\x00", "a database"),
        ("monjin.dump", "x", "kind of file"),
        ("backup", b"PGDMP\x01\x10", "a database"),
        ("backup.sql", "--\n-- PostgreSQL database dump\n--\n", "a database"),
        ("all.sql", "--\n-- PostgreSQL database cluster dump\n--\n", "a database"),
        ("Selected.txt", "#separator:tab", "an Anki export"),
        ("words", b"PK\x03\x04", "an archive"),
    ],
)
def test_blocked(repo, path, data, reason):
    if path.startswith("scripts/"):  # the check has to read its own file too
        data = (SCRIPTS / "check_sensitive.py").read_text("utf-8") + data
    result = commit(repo, path, data)
    assert result.returncode != 0 and reason in result.stdout + result.stderr
    assert MAIL not in result.stdout + result.stderr


@pytest.mark.parametrize("message", [f"for {TERM}", f"# {TERM}\nbody", f"title\n\n{MAIL}"])
def test_commit_message(repo, message):
    result = commit(repo, message=message)
    assert result.returncode != 0 and "commit message" in result.stdout + result.stderr


def test_real_address_of_the_author(repo):
    run(repo, "git", "config", "user.email", MAIL)
    result = commit(repo)
    assert result.returncode != 0 and "author of the commit" in result.stdout + result.stderr


def test_what_is_staged_counts(repo):
    (repo / "a.md").write_text(MAIL)
    run(repo, "git", "add", "a.md")
    (repo / "a.md").write_text("clean")
    assert run(repo, "git", "commit", "-m", "x").returncode != 0


def test_terms_of_the_main_checkout_count_in_a_worktree(repo):
    assert commit(repo, "base.md").returncode == 0
    tree = repo.parent / "tree"
    run(repo, "git", "worktree", "add", str(tree), "-b", "tree", check=True)
    result = commit(tree, data=TERM)
    assert result.returncode != 0 and "a.md, line 1: term" in result.stdout + result.stderr


def test_a_missing_list_stops_the_commit(repo):
    (repo / "local/.sensitive-terms").unlink()
    result = commit(repo)
    assert result.returncode != 0 and "is missing" in result.stdout + result.stderr
