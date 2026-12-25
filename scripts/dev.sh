#!/usr/bin/env bash
# Starts Monjin on this computer: starts, backs up and updates the database, then runs backend and frontend.
# Leaves the database running: compose.yaml says who else uses it.
# Usage: scripts/dev.sh            # http://127.0.0.1:8771
#        scripts/dev.sh --demo     # invented cards and an own, empty database, no Anki needed
#        scripts/dev.sh --reload   # restart the backend when its code changes
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="$HOME/.local/bin:$HOME/.bun/bin:$PATH:$HOME/.docker/bin"
export MONJIN_BACKEND_PORT="${MONJIN_BACKEND_PORT:-8770}" MONJIN_FRONTEND_PORT="${MONJIN_FRONTEND_PORT:-8771}"

demo="" reload=() migrate=()
for arg in "$@"; do
  case "$arg" in
    --demo) demo=1 ;;
    # Not the default: when the code or database doesn't fit, the watcher stays up without a backend.
    --reload) reload=(--reload --reload-dir app) ;;
    *) echo "Unknown option: $arg"; exit 2 ;;
  esac
done

pids=()
stop() { trap - EXIT INT TERM; for p in ${pids[@]+"${pids[@]}"}; do kill "$p" 2>/dev/null || true; done; wait; }
trap stop EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

docker info >/dev/null || { echo "Monjin's database needs Docker, which doesn't answer. The reason is above. Usually it isn't running: start it and try again."; exit 1; }
docker compose up --detach --wait || { echo "Monjin's database didn't start. The reason is above."; exit 1; }

if [[ -n "$demo" ]]; then
  port="${MONJIN_DEMO_ANKI_PORT:-8776}"
  export MONJIN_DB_NAME=monjin_demo MONJIN_ANKI_URL="http://127.0.0.1:$port"
  migrate=(--recreate)
  (cd backend && exec uv run --locked python -m tests.fake_anki "$port") & pids+=($!)
fi

cd backend
uv run --locked python -m app.core.migrations ${migrate[@]+"${migrate[@]}"}
uv run --locked python -m app.account_links
uv run --locked uvicorn app.main:app --host 127.0.0.1 --port "$MONJIN_BACKEND_PORT" ${reload[@]+"${reload[@]}"} & pids+=($!)
cd ../frontend
bun run dev & pids+=($!)

# If one part stops, stop the rest: a website without its backend only looks broken.
while sleep 1; do
  for p in "${pids[@]}"; do
    kill -0 "$p" 2>/dev/null || { echo "A part of Monjin stopped, so Monjin stops. The reason is above."; exit 1; }
  done
done
