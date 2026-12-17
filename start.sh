#!/usr/bin/env bash
# Starts the backend (http://localhost:8000) and frontend (http://localhost:5173).
# First run creates the Python venv and installs dependencies. Ctrl+C stops both.
set -e
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

ok_python() { "$1" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' 2>/dev/null; }
PY=""
for c in python3.13 python3.12 python3.11 python3.10 python3 python; do
  if command -v "$c" >/dev/null && ok_python "$c"; then PY="$c"; break; fi
done
if [ -z "$PY" ]; then
  echo "Python 3.10 or newer is required. Found: $(python3 --version 2>&1 || echo none)"
  echo "Install one (macOS: brew install python@3.12) and run this again."
  exit 1
fi
command -v npm >/dev/null || { echo "Node 18+ (with npm) is required but was not found."; exit 1; }

cd "$ROOT/backend"
# A venv built by an older Python can't install the requirements, so rebuild it.
if [ -d .venv ] && ! ok_python .venv/bin/python; then rm -rf .venv; fi
[ -d .venv ] || "$PY" -m venv .venv
[ -f .env ] || cp .env.example .env
.venv/bin/pip install -q -r requirements.txt

cd "$ROOT/frontend"
[ -d node_modules ] || npm install --no-audit --no-fund

# Stop everything this script started when it exits or is interrupted.
trap 'trap - INT TERM EXIT; kill 0' INT TERM EXIT

(cd "$ROOT/backend" && exec .venv/bin/uvicorn app.main:app --reload --port 8000) &
BACK=$!
(cd "$ROOT/frontend" && exec npm run dev) &
FRONT=$!

echo
echo "Skill Sentinel: http://localhost:5173"
echo "Press Ctrl+C to stop."
echo

# If either side dies, stop the other instead of leaving a half-running app.
while kill -0 "$BACK" 2>/dev/null && kill -0 "$FRONT" 2>/dev/null; do sleep 1; done
