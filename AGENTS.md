# AGENTS.md

Chatbot: a Next.js (TypeScript) chat UI with a FastAPI (Python) backend.

## Layout

- `frontend/`: the Next.js app (App Router, TypeScript, npm). Pages and global
  styles in `frontend/src/app/`, shared components in `frontend/src/components/`.
  Unit tests are `*.test.tsx` files next to the code they test under
  `frontend/src/`, run by Vitest.
- `backend/`: the FastAPI app, managed with uv. The ASGI app is `app` in
  `backend/app/main.py`; tests live in `backend/tests/`.

`factory/checks.sh` runs a side's checks once its manifest
(`frontend/package.json`, `backend/pyproject.toml`) exists.

Before changing frontend code, read `frontend/AGENTS.md`. It is managed by
Next.js and points at the version-matched docs in
`frontend/node_modules/next/dist/docs/`.

## Setup (fresh checkout)

Needs Node.js 22.22+ or 24.15+ with npm, and uv.

- Frontend: `cd frontend && npm ci`. Copy `frontend/.env.example` to
  `frontend/.env.local` if it exists.
- Backend: `cd backend && uv sync`. Copy `backend/.env.example` to
  `backend/.env` if it exists. The backend reads its settings from the process
  environment and doesn't load `backend/.env` by itself; apply it with
  `uv run --env-file .env …`.

Secrets such as model API keys live only in the backend's environment, never in
a `NEXT_PUBLIC_*` variable.

## Dev servers

Given a port `P` (the factory gives each agent one), the frontend runs on `P`
and the backend on `P+5`:

```bash
P=<your port>
(cd backend && CORS_ORIGINS="http://localhost:$P" uv run uvicorn app.main:app --port $((P+5))) &
(cd frontend && NEXT_PUBLIC_API_BASE_URL="http://localhost:$((P+5))" npm run dev -- --port "$P") &
```

The frontend reads the backend's URL only from `NEXT_PUBLIC_API_BASE_URL`; the
backend reads allowed browser origins from `CORS_ORIGINS`. Stop both by the PIDs
listening on `P` and `P+5` (`lsof -tiTCP:<port> -sTCP:LISTEN`), never by process
name.

## Validation

`bash factory/checks.sh` from the repo root runs these for each side that exists
and must exit 0:

- Frontend: `npm ci`, `npm run lint`, `npm run typecheck`, `npm test`,
  `npm run build`. `frontend/package.json` must define the `lint`,
  `typecheck` (`next typegen && tsc --noEmit`), `test` (runs once and
  exits, e.g. `vitest run`) and `build` scripts, and `package-lock.json` is
  committed.
- Backend: `uv sync --locked`, `uv run ruff check .`,
  `uv run ruff format --check .`, `uv run mypy .`, `uv run pytest`. Ruff, mypy
  and pytest are dev dependencies in `backend/pyproject.toml`, and `uv.lock` is
  committed.

## Software factory

`/factory run` builds every open GitHub issue labeled `factory` through
intake → spec → build → gate → review → approve, one PR per issue. State is in
`factory/jobs/` (gitignored); `factory/bin/job` is its only writer. Checks:
`factory/checks.sh`. Dashboard: `cd factory && python3 -m http.server`, then
open http://localhost:8000/dashboard.html.

Each job works in its own git worktree, a full checkout of the repo at
`.worktrees/<job-id>` (gitignored). A tool run from the repo root that doesn't
read `.gitignore` sees those copies too; exclude `.worktrees/` in its config.
