#!/usr/bin/env bash
# The repo's checks. Exit 0 only when the branch is fit to review.
#
# The gate runs this script from the main checkout with the job's worktree as
# the working directory. Keep it fast, deterministic and non-interactive: no
# watch modes, no prompts, nothing that rewrites files.
#
# Each side runs only once its manifest exists, so the empty repo passes and the
# job that scaffolds a side brings its checks to life. See AGENTS.md for the
# scripts and dev dependencies each side must define.
set -euo pipefail

export CI=1 NEXT_TELEMETRY_DISABLED=1

ran=0

if [[ -f frontend/package.json ]]; then
  ran=1
  echo "== frontend (Next.js)"
  (
    cd frontend
    npm ci --prefer-offline --no-audit --no-fund
    npm run lint
    npm run typecheck
    npm test
    npm run build
  )
fi

if [[ -f backend/pyproject.toml ]]; then
  ran=1
  echo "== backend (FastAPI)"
  (
    cd backend
    uv sync --locked
    uv run --locked ruff check .
    uv run --locked ruff format --check .
    uv run --locked mypy .
    uv run --locked pytest
  )
fi

if [[ $ran -eq 0 ]]; then
  echo "checks.sh: no frontend/package.json or backend/pyproject.toml yet; nothing to check."
fi
