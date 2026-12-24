#!/usr/bin/env bash
# One-time setup on a machine. Safe to run again.
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="$HOME/.local/bin:$HOME/.bun/bin:$PATH:$HOME/.docker/bin"

command -v uv >/dev/null || { echo "uv is missing. Install it: https://docs.astral.sh/uv/"; exit 1; }
command -v bun >/dev/null || { echo "bun is missing. Install it: https://bun.sh"; exit 1; }
docker compose version >/dev/null 2>&1 || { echo "Docker or its Compose plugin is missing. Install it: https://docs.docker.com/get-started/get-docker/"; exit 1; }
# An older bun can't read the lock file.
need=1.4 have=$(bun --version)
[[ "$(printf '%s\n' "$need" "$have" | sort -V | head -1)" == "$need" ]] || { echo "bun $have is too old, Monjin needs $need. Run: bun upgrade"; exit 1; }
git rev-parse --git-dir >/dev/null 2>&1 || { echo "This is not a git checkout. Get Monjin with: git clone https://github.com/WasumiLab/Monjin.git"; exit 1; }

git config core.hooksPath .githooks
echo "✓ Personal-data check runs before every commit"

mkdir -p local/backups
[[ -f local/.sensitive-terms ]] || cat > local/.sensitive-terms <<'T'
# One term per line (names, employer, anything that must never be public). Blocked by scripts/check_sensitive.py.
T
git check-ignore -q local || { echo "⛔ local/ is not gitignored: fix .gitignore first"; exit 1; }
echo "✓ local/ holds your backups and is never committed"

(cd backend && uv sync --quiet --locked)
(cd frontend && bun install --frozen-lockfile >/dev/null)
echo "✓ Dependencies installed"

case "$(git config user.email || true)" in
  *noreply*) ;;
  *) echo "⚠️  To commit here, set GitHub's private address first:"
     echo "   git config --local user.email <id>+<name>@users.noreply.github.com" ;;
esac
echo "Start Monjin with scripts/dev.sh"
