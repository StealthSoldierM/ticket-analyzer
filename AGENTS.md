# AGENTS.md

This file provides guidance to puku-cli when working with code in this repository.

## Project

**Ticket Analyzer** — minimal full-stack app for the SUST CSE Carnival 2026 workshop
(`SUST_CSE_Carnival_2026_Workshop_Task_Instructions.docx` in repo root).

The workshop task document is the source of truth. Appendix A ("Reference PRD")
defines scope, API contracts, data model, env vars, and acceptance criteria.
Read it before any non-trivial change. Do not invent features outside the PRD's
"Minimal Scope" table.

## Stack (locked by PRD)

- Frontend: React + Vite, production build served by Nginx, port 3000
- Backend: FastAPI + Uvicorn, port 8000
- Model: `distilbert-base-uncased-finetuned-sst-2-english` (POSITIVE / NEGATIVE labels)
- Database: PostgreSQL, named Docker volume
- Orchestration: Docker Compose (local + VM)

Do not substitute the model, framework, or DB. The workshop grader checks for the
exact distilbert-sst-2 output (POSITIVE/NEGATIVE, not LABEL_0/LABEL_1).

## Required Environment Variables

Backend container:

- `DATABASE_URL` — `postgresql://postgres:postgres@db:5432/ticket_db`
- `MODEL_NAME` — `distilbert-base-uncased-finetuned-sst-2-english`
- `HF_HOME` — `/opt/hf-cache` (weights baked at build time, not runtime)
- `TRANSFORMERS_OFFLINE=1` — fail loud if weights missing

Frontend container:

- `VITE_API_BASE_URL=/api` — Nginx reverse-proxies `/api` to the backend service

## Repository Layout

```
ticket-analyzer/
├── PRD.md
├── README.md
├── docker-compose.yml
├── backend/
│   ├── Dockerfile
│   └── app/
└── frontend/
    ├── Dockerfile
    └── src/
```

Mirror this layout exactly. `Puku` scaffolds from the PRD — do not introduce
extra top-level directories.

## Docker Requirements (non-obvious)

- Backend `Dockerfile` installs torch from the CPU-only index:
  `--index-url https://download.pytorch.org/whl/cpu` (keeps image ~600–800 MB).
- Backend `Dockerfile` runs `from_pretrained()` during build so weights are
  baked into the image. `HF_HOME` must be set so the runtime finds the cache.
- Load the model **once at backend startup**, not lazily on first request —
  the live demo's first ticket submission must be fast.
- Backend creates the `tickets` table on startup via
  `SQLAlchemy Base.metadata.create_all(engine)` — no manual migrations.
- `docker-compose.yml` uses `depends_on` with a Postgres `healthcheck` so the
  backend waits for the DB on cold boot.
- Frontend Nginx reverse-proxies `/api` to the backend service on the internal
  Docker network. This removes the need for CORS and lets the same image work
  on localhost and on the Poridhi Lab VM. If you bypass the proxy, the
  backend must enable `FastAPI CORSMiddleware` for the frontend origin.

## Commands

- Local: `docker compose up --build`
- Lab VM: `docker compose up -d` (uses DockerHub images, not local build)
- Backend image: `<dockerhub-username>/ticket-analyzer-backend:v1`
- Frontend image: `<dockerhub-username>/ticket-analyzer-frontend:v1`
- DB image: official `postgres`

## Secrets Policy (strict)

- Never read, log, or commit AWS, DockerHub, or Poridhi Lab credentials.
- AWS / Poridhi credentials come from the Poridhi Lab environment at deploy
  time — pull from there, do not store in the repo.
- `.env`, `.env.*`, and any `credentials*` file must be in `.gitignore` at
  scaffold time.
- When a `.env.example` is needed, use placeholder values like
  `<your-dockerhub-username>` and `<from-poridhi-lab>`. Puku must never read
  the contents of a real `.env`.

## Workflow (strict, in order)

1. **Task 1 — Build & run locally.** Scaffold via Puku Editor/CLI, run with
   `docker compose up --build`, run `/verify-local` until all dry-run
   criteria pass.
2. **Task 2 — Deploy.** Push source to GitHub, push images to DockerHub,
   deploy to the Poridhi Lab VM (or AWS) via Puku CLI using
   `docker compose up -d` against the published images. Use `/deploy-vm`.
3. **Task 3 — Document.** `/sync-readme` to produce `README.md` and keep
   `PRD.md` in sync with the final repo state.

Do not skip tasks. Documentation in Task 3 must reflect the actual deployed
URLs, not placeholders.

## Dry-Run Acceptance Criteria

Puku must verify these before declaring Task 1 done:

- `GET /health` returns `ok`.
- `POST /tickets` returns a ticket with a real `distilbert-sst-2` sentiment
  (POSITIVE or NEGATIVE, not LABEL_0/LABEL_1) and a confidence float.
- `GET /tickets` returns the saved ticket.
- A submitted ticket is still visible after a page refresh
  (Postgres persistence, not in-memory).
- Backend container starts with no network access to `huggingface.co` —
  proves weights are baked, not downloaded at runtime.
- Fresh Postgres volume: `tickets` table is created automatically and
  `POST /tickets` succeeds.
- Frontend successfully submits a ticket from a browser that is **not** on
  the VM's localhost (validates the `/api` reverse-proxy setup).

## API Contract (do not change)

- `GET /health` — backend status.
- `POST /tickets` — body `{title, message, category?}`; response
  `{id, title, sentiment, confidence, created_at}`.
- `GET /tickets` — list of saved tickets, newest first.

## Data Model

`tickets(id integer PK, title text, message text, category text, sentiment text, confidence float, created_at timestamp)`.
Backend sets `id` and `created_at`; everything else comes from the user or model.

## Tips From the Workshop Doc

- Pre-build and push the backend image early — the model download is slow.
- Keep secrets out of Git. Pull AWS creds from the Poridhi Lab at deploy time only.
- The demo is judged on the **live** deployed URL, not just localhost.

