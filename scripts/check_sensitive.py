"""Blocks commits that contain personal data (.claude/rules/privacy.md). Standard library only.

    check_sensitive.py                  what is staged, and who commits it (pre-commit)
    check_sensitive.py --all            every tracked file (CI)
    check_sensitive.py --message FILE   a commit message (commit-msg)

Personal terms are in local/.sensitive-terms: one per line, # starts a comment. The staged content is
read, not the working copy, so a file edited after `git add` can't hide. Tests: test_check_sensitive.py.
"""

import os
import re
import subprocess
import sys
import unicodedata
from pathlib import Path, PurePosixPath

FORBIDDEN_PATH = re.compile(
    r"^local(/|$)|(^|/)\.sensitive-terms$|(^|/)\.env(\..+)?$|(^|/)\.claude/settings\.local\.json$"
    # Also with something added, as in monjin.db.bak.
    r"|\.(db|sqlite3?|apkg|colpkg|anki2|anki21b?|pem|key|csv|tsv|xlsx?|ods|zip|gz|tgz|tar|7z|dump)([.-][^/]*)?$",
    re.I,
)
FORBIDDEN_START = {
    b"SQLite format 3": "a database",
    b"PGDMP": "a database",
    b"--\n-- PostgreSQL database": "a database",
    b"#separator:": "an Anki export",
    b"PK\x03\x04": "an archive",
}
PATTERNS = {
    "token or key": re.compile(
        r"gh[pousr]_[A-Za-z0-9]{20,}|github_pat_\w{20,}|(?<![A-Za-z0-9])sk-[\w-]{20,}|hf_[A-Za-z0-9]{20,}"
        r"|AKIA[0-9A-Z]{16}|BEGIN [A-Z ]*PRIVATE KEY"
    ),
    "email address": re.compile(r"[\w.%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}"),
    "path with a user name": re.compile(r"/(?:Users|home)/[\w.-]+"),
}
ALLOWED_EMAIL = re.compile(r"@users\.noreply\.github\.com$|^noreply@|@example\.(com|org)$", re.I)
TERMS_FILE = "local/.sensitive-terms"


def git(*args: str) -> bytes:
    return subprocess.run(["git", *args], check=True, capture_output=True).stdout


def fold(text: str) -> str:
    """Ü as one character or as U with a mark, large or small: all the same."""
    return unicodedata.normalize("NFKC", text).casefold()


def readings(data: bytes) -> list[str]:
    """The content as text, in every encoding it may be in."""
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return [data.decode("utf-16", "replace")]
    try:
        return [data.decode("utf-8")]
    except UnicodeDecodeError:
        encodings = ("utf-8", "latin-1", "shift_jis", "utf-16-le", "utf-16-be")
        return [data.decode(e, "replace") for e in encodings]


def load_terms() -> list[str]:
    # In a git worktree local/ is missing, so the list of the main checkout counts too.
    main_checkout = Path(os.fsdecode(git("rev-parse", "--git-common-dir")).strip()).resolve().parent
    files = {p for p in (Path(TERMS_FILE).resolve(), main_checkout / TERMS_FILE) if p.is_file()}
    lines = [line.strip() for p in files for line in p.read_text("utf-8-sig").splitlines()]
    terms = [line for line in lines if line and not line.startswith("#")]
    if not os.environ.get("CI"):
        if not files:
            sys.exit(f"⛔ {TERMS_FILE} is missing. Run scripts/setup.sh first.")
        if not terms:
            print(f"⚠️  {TERMS_FILE} is empty: names and employers are not checked.")
    return terms


def search(label: str, data: bytes, terms: list[str]) -> list[str]:
    """Problems with their line, never with the text found: the output may end up in a log."""
    problems = set()
    for text in readings(data):
        for number, line in enumerate(text.splitlines(), 1):
            for kind, pattern in PATTERNS.items():
                found = pattern.findall(line)
                if kind == "email address":
                    found = [m for m in found if not ALLOWED_EMAIL.search(m)]
                if found:
                    problems.add(f"{label}, line {number}: {kind}")
            folded = fold(line)
            if any(fold(term) in folded for term in terms):
                problems.add(f"{label}, line {number}: term from {TERMS_FILE}")
    return sorted(problems)


def check_file(path: str, terms: list[str]) -> list[str]:
    if PurePosixPath(path).name == ".env.example":
        pass
    elif FORBIDDEN_PATH.search(path):
        return [f"{path}: personal or secret kind of file. Run: git rm --cached '{path}'"]
    problems = search(f"file name {path}", path.encode(), terms)
    data = git("show", f":{path}")
    for start, kind in FORBIDDEN_START.items():
        if data.startswith(start):
            return [*problems, f"{path}: {kind}"]
    return problems + search(path, data, terms)


def main(args: list[str]) -> int:
    message = Path(args[1]).read_bytes() if args[:1] == ["--message"] else None
    os.chdir(os.fsdecode(git("rev-parse", "--show-toplevel")).strip())
    terms = load_terms()
    if message is not None:
        # Lines with # too: git only drops them when the message was written in an editor.
        problems = search("commit message", message, terms)
    else:
        listing = ["ls-files", "-z"]
        problems = []
        if args != ["--all"]:
            listing = ["diff", "--cached", "--name-only", "--diff-filter=ACMRT", "-z"]
            for role in ("AUTHOR", "COMMITTER"):
                problems += search(f"{role.lower()} of the commit", git("var", f"GIT_{role}_IDENT"), terms)
        for path in filter(None, os.fsdecode(git(*listing)).split("\0")):
            problems += check_file(path, terms)
    if problems:
        print("⛔ Personal data must not be committed (.claude/rules/privacy.md):", *problems, sep="\n  ")
        if any(p.startswith(("author", "committer")) for p in problems):
            print(
                "Use GitHub's private address: "
                "git config --local user.email <id>+<name>@users.noreply.github.com"
            )
        return 1
    if message is None:
        print("Personal-data check passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
