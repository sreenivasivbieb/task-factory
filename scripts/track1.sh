#!/usr/bin/env bash
# Track 1 in one command, with a live dashboard (see scripts/track1.py):
#
#   bash scripts/track1.sh click [--benchmark AGENT:MODEL ...] [--skip-harbor] [--plain]
#   bash scripts/track1.sh status [click]
#
# Runs on Linux / WSL2 with Docker running and harbor==0.25.* on PATH (the preflight checks both).
# In the factory container:  scripts/factory-docker bash scripts/track1.sh click
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="$HOME/.local/bin:$PATH"
# Optional local secrets file (never committed): GEMINI_API_KEY=..., OPENROUTER_API_KEY=...
if [ -f "$HOME/.config/task-factory/secrets.env" ]; then set -a; . "$HOME/.config/task-factory/secrets.env"; set +a; fi
if [ -z "${HARBOR_BIN:-}" ] && command -v harbor >/dev/null 2>&1; then export HARBOR_BIN="$(command -v harbor)"; fi

# The project's venv when it works here; else a system Python that has the factory installed (the factory
# container); else uv, which creates the venv on a fresh clone. Never `uv run` against a venv that belongs
# to another machine or container (it would be rebuilt under a running job).
if [ -x .venv/bin/python ] && .venv/bin/python -c "import rich, pydantic" >/dev/null 2>&1; then
  exec .venv/bin/python scripts/track1.py "$@"
elif command -v python3 >/dev/null 2>&1 && python3 -c "import rich, pydantic, factory" >/dev/null 2>&1; then
  exec python3 scripts/track1.py "$@"
elif command -v uv >/dev/null 2>&1; then
  exec uv run python scripts/track1.py "$@"
fi
echo "track1: no Python environment with the factory's dependencies; run 'uv sync' first" >&2
exit 2
