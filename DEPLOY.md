# Deployment Guide — Ticket Analyzer

This document covers the two deploy paths for the workshop.

## 1. Local build & run (Task 1)

Prereqs: Docker Engine 24+ with the `compose` v2 plugin, ~3 GB free disk
for the model weights baked into the backend image.

```bash
cp .env.example .env             # only if you want to override defaults
docker compose up --build
```

Endpoints:
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- Postgres: localhost:5432 (user/pass `postgres`/`postgres`, db `ticket_db`)

Stop the stack with `docker compose down`. Add `-v` to also remove the
named Postgres volume (deletes all tickets — useful for the fresh-volume
dry-run check).

## 2. Cloud deploy (Task 2)

The image names are fixed by the workshop PRD:

- `<dockerhub-username>/ticket-analyzer-backend:v1`
- `<dockerhub-username>/ticket-analyzer-frontend:v1`

### Step 1 — Tag and push

```bash
docker compose build
docker tag ticket-analyzer-backend   <dockerhub-username>/ticket-analyzer-backend:v1
docker tag ticket-analyzer-frontend <dockerhub-username>/ticket-analyzer-frontend:v1
docker push <dockerhub-username>/ticket-analyzer-backend:v1
docker push <dockerhub-username>/ticket-analyzer-frontend:v1
```

The backend image is ~700 MB (torch CPU + distilbert weights). Push it
early — the model download during build is the slow part.

### Step 2 — VM-side compose file

On the Poridhi Lab VM (or AWS), use a compose file that **pulls** the
images instead of building them. Save this as `docker-compose.vm.yml`
on the VM:

```yaml
services:
  db:
    image: postgres:16-alpine
    environment:
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres
      POSTGRES_DB: ticket_db
    volumes:
      - pgdata:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres -d ticket_db"]
      interval: 5s
      timeout: 5s
      retries: 10

  backend:
    image: <dockerhub-username>/ticket-analyzer-backend:v1
    environment:
      DATABASE_URL: postgresql://postgres:postgres@db:5432/ticket_db
      MODEL_NAME: distilbert-base-uncased-finetuned-sst-2-english
      HF_HOME: /opt/hf-cache
      TRANSFORMERS_OFFLINE: "1"
    depends_on:
      db:
        condition: service_healthy
    healthcheck:
      test: ["CMD", "python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:8000/health').read()"]
      interval: 10s
      timeout: 5s
      retries: 12
      start_period: 30s
    ports:
      - "8000:8000"

  frontend:
    image: <dockerhub-username>/ticket-analyzer-frontend:v1
    environment:
      VITE_API_BASE_URL: /api
    depends_on:
      backend:
        condition: service_healthy
    ports:
      - "80:3000"

volumes:
  pgdata:
```

### Step 3 — Bring it up

```bash
docker compose -f docker-compose.vm.yml pull
docker compose -f docker-compose.vm.yml up -d
docker compose -f docker-compose.vm.yml ps
```

### Step 4 — Verify against the public URL

The workshop grader checks the **live** deployed URL, not localhost.
From your laptop (or any browser not on the VM):

```bash
curl -fsS http://<vm-public-host>/api/health
# → {"status":"ok"}

curl -fsS -X POST http://<vm-public-host>/api/tickets \
  -H 'content-type: application/json' \
  -d '{"title":"Lab VM issue","message":"My lab VM is not opening.","category":"lab"}'
# → {"id":1,"title":"Lab VM issue","sentiment":"NEGATIVE","confidence":0.99,"created_at":"…"}
```

If `sentiment` is `LABEL_0` or `LABEL_1`, the wrong model is loaded —
re-check `MODEL_NAME` and the `from_pretrained()` step in the backend
Dockerfile.

## Credentials — never commit any of these

- AWS / Poridhi Lab access keys
- DockerHub password (use `docker login`, never paste in compose)
- Postgres password (the default `postgres` is fine for the demo, but
  override in production)

Pull AWS creds from the Poridhi Lab at deploy time only. The Puku CLI
(or `aws configure`) is the right place to enter them — never write
them into a file in this repo.