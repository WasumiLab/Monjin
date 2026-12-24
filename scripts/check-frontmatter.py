"""Checks that the header of every rule, agent, skill and compound doc can be read.

A header with a mistake, such as an unquoted colon, makes Claude Code skip the file without a word.
Run in backend/: uv run python ../scripts/check-frontmatter.py
"""

import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
REQUIRED = {
    ".claude/agents/*.md": {"name", "description"},
    ".claude/rules/*.md": {"description"},
    ".claude/skills/*/SKILL.md": {"name", "description"},
    "compound-docs/2*.md": {"date", "topic", "status"},
}

problems = []
for pattern, required in REQUIRED.items():
    for path in sorted(ROOT.glob(pattern)):
        parts = path.read_text(encoding="utf-8").split("---\n", 2)
        try:
            header = yaml.safe_load(parts[1]) if len(parts) == 3 and not parts[0] else None
        except yaml.YAMLError as e:
            header, reason = None, str(e).splitlines()[0]
        else:
            reason = "no header"
        if not isinstance(header, dict):
            problems.append(f"{path.relative_to(ROOT)}: {reason}")
        elif missing := required - header.keys():
            problems.append(f"{path.relative_to(ROOT)}: missing {', '.join(sorted(missing))}")
        elif "name" in required:
            expected = path.parent.name if path.name == "SKILL.md" else path.stem
            if header["name"] != expected:
                problems.append(f"{path.relative_to(ROOT)}: name should be {expected}")

print("\n".join(problems) or "Headers are fine.")
sys.exit(bool(problems))
