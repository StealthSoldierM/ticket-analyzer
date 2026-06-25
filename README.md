# Ticket Analyzer

A minimal full-stack application that accepts a support ticket, analyzes
its sentiment with a tiny Hugging Face model, stores the ticket in
PostgreSQL, and shows the ticket history in a small React frontend.

Built for the **SUST CSE Carnival 2026 — Codex Community Hackathon** workshop.

## Architecture

```
Browser  →  React/Vite (Nginx, :3000)
                ↓ /api reverse-proxy
            FastAPI (Uvicorn, :8000)
                ↓
            distilbert-sst-2 (sentiment)   PostgreSQL (tickets)
```

| Component  | Tech                                             | Port |
|------------|--------------------------------------------------|------|
| Frontend   | React 18 + Vite, production build served by Nginx | 3000 |
| Backend    | FastAPI + Uvicorn                                | 8000 |
| Model      | `distilbert-base-uncased-finetuned-sst-2-english` | —    |
| Database   | PostgreSQL 16 with a named volume                | 5432 |
| Deploy     | Docker Compose (local + Poridhi Lab VM)          | —    |

## Local setup

Prereqs: Docker Engine 24+ with the `compose` v2 plugin.

```bash
cp .env.example .env                # optional, defaults are fine
docker compose up --build
```

Then open:
- http://localhost:3000 — the React UI
- http://localhost:8000/health — backend health check (`{"status":"ok"}`)

Stop with `Ctrl-C` or `docker compose down`. Add `-v` to also delete the
Postgres volume.

### Run from the DockerHub images (mirrors the VM deploy locally)

```bash
DOCKERHUB_USERNAME=<your-dockerhub-username> docker compose -f DEPLOY.dockerhub.yml up -d
```

## API reference

### `GET /health`

Returns the backend status.

```bash
curl -fsS http://localhost:8000/health
# → {"status":"ok"}
```

### `POST /tickets`

Create a ticket and analyze its sentiment.

Request:
```json
{
  "title": "Lab VM issue",
  "message": "My lab VM is not opening before the deadline.",
  "category": "lab"
}
```

Response (201 Created):
```json
{
  "id": 1,
  "title": "Lab VM issue",
  "sentiment": "NEGATIVE",
  "confidence": 0.999,
  "created_at": "2026-05-20T10:30:00"
}
```

`sentiment` is `POSITIVE` or `NEGATIVE` from the real
`distilbert-sst-2` model (not `LABEL_0`/`LABEL_1`).

### `GET /tickets`

List saved tickets, newest first.

```bash
curl -fsS http://localhost:8000/tickets
```

## Data model

`tickets(id integer PK, title text, message text, category text, sentiment text, confidence float, created_at timestamp)`

The backend sets `id` and `created_at`. The model produces `sentiment`
and `confidence`. `title`, `message`, and `category` come from the
request.

## Environment variables

| Service  | Variable               | Default                                                                |
|----------|------------------------|------------------------------------------------------------------------|
| backend  | `DATABASE_URL`         | `postgresql://postgres:postgres@db:5432/ticket_db`                    |
| backend  | `MODEL_NAME`           | `distilbert-base-uncased-finetuned-sst-2-english`                      |
| backend  | `HF_HOME`              | `/opt/hf-cache`                                                        |
| backend  | `TRANSFORMERS_OFFLINE` | `1` (fail loud if weights missing)                                    |
| frontend | `VITE_API_BASE_URL`    | `/api` (Nginx reverse-proxies `/api` to `backend:8000`)               |

## Deployment

See [DEPLOY.md](./DEPLOY.md) for the full push-to-DockerHub and
Poridhi-Lab-VM walkthrough.

**Short version:**

```bash
# 1. Tag and push (run once, before the live demo)
docker compose build
docker tag ticket-analyzer-backend   <dockerhub-username>/ticket-analyzer-backend:v1
docker tag ticket-analyzer-frontend <dockerhub-username>/ticket-analyzer-frontend:v1
docker push <dockerhub-username>/ticket-analyzer-backend:v1
docker push <dockerhub-username>/ticket-analyzer-frontend:v1

# 2. On the VM, use the deploy compose file (pulls, doesn't build)
docker compose -f docker-compose.vm.yml up -d
```

## Repository structure

```
ticket-analyzer/
├── AGENTS.md                # puku-cli guidance for AI agents
├── README.md                # this file
├── PRD.md                   # the source-of-truth product requirements
├── DEPLOY.md                # local + cloud deploy walkthrough
├── docker-compose.yml       # local stack
├── .env.example             # environment variable template
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── app/
│       ├── main.py          # FastAPI entrypoint
│       ├── database.py
│       ├── models.py
│       ├── schemas.py
│       └── sentiment.py
└── frontend/
    ├── Dockerfile
    ├── nginx.conf           # serves the build + reverse-proxies /api
    ├── package.json
    ├── vite.config.js
    ├── index.html
    └── src/
        ├── main.jsx
        ├── App.jsx
        └── styles.css
```

## Links

- GitHub repo: <insert repo URL>
- DockerHub backend image: `docker.io/<dockerhub-username>/ticket-analyzer-backend:v1`
- DockerHub frontend image: `docker.io/<dockerhub-username>/ticket-analyzer-frontend:v1`
- Live URL: <insert deployed URL>
- Workshop doc: `SUST_CSE_Carnival_2026_Workshop_Task_Instructions.docx` (in repo root)
- PRD: see [PRD.md](./PRD.md)
- puku-cli: <https://puku.sh>
- Poridhi Lab: <https://poridhi.io>

## Troubleshooting

- **`sentiment` comes back as `LABEL_0`/`LABEL_1`** — the wrong model
  is loaded. Check `MODEL_NAME` in `.env` (or the `backend`
  environment in compose) and confirm the backend `Dockerfile` runs
  `from_pretrained('distilbert-base-uncased-finetuned-sst-2-english')`
  during build with `HF_HOME=/opt/hf-cache`.
- **Backend can't connect to the DB on first run** — make sure the
  compose file uses `depends_on: db: { condition: service_healthy }`
  and the Postgres healthcheck is in place. The current `docker-compose.yml`
  already does this.
- **Frontend shows `backend: unreachable`** — the Nginx reverse-proxy
  isn't working. Confirm the frontend container can resolve `backend`
  on the internal Docker network (`docker compose exec frontend getent hosts backend`).
- **First POST is slow** — the model is loaded once at backend startup.
  If the cold start is slow, the model wasn't baked into the image;
  re-check the `from_pretrained()` build step.
- **Port conflicts** — adjust the `ports:` mapping in `docker-compose.yml`
  (e.g., `"8080:8000"` to put the backend on host port 8080).

## License

Workshop demo. Treat as MIT for the purposes of the hackathon.