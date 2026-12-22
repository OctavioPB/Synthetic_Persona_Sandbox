# Setup and troubleshooting

> Technical reference for [Synthetic Persona Sandbox](../README.md).

## Prerequisites

| Tool | Version | Install |
|------|---------|---------|
| **Docker Desktop** | 24+ | [docs.docker.com](https://docs.docker.com/get-docker/) |
| **Python** | 3.11+ | [python.org](https://www.python.org/downloads/) |
| **uv** | latest | `curl -LsSf https://astral.sh/uv/install.sh \| sh` |
| **Node.js** | 20 LTS | [nodejs.org](https://nodejs.org/) |
| **Anthropic API key** | — | [console.anthropic.com](https://console.anthropic.com/) |

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/OctavioPB/Synthetic_Persona_Sandbox.git
cd Synthetic_Persona_Sandbox
```

### 2. Configure environment variables

```bash
cp .env.example .env
```

For local development, only `ANTHROPIC_API_KEY` must be set. The other defaults in
`.env.example` match `docker-compose.yml`. The values you are most likely to change:

| Variable | Default | Notes |
|----------|---------|-------|
| `ANTHROPIC_API_KEY` | — | Required for real simulations |
| `POSTGRES_HOST` / `POSTGRES_PORT` | `localhost` / `5432` | Database `synthetic_persona`, user `spb_user`, password `changeme` |
| `REDIS_HOST` / `REDIS_PORT` | `localhost` / `6379` | Cache, rate limiter and job queue |
| `AUTH_REQUIRED` | `false` | `false` makes every request an admin guest. Set `true` outside local development |
| `AUTH_MODE` | `dev` | `dev` enables `POST /auth/dev-token`. Any other value disables it |
| `JWT_SECRET` | `dev-secret-change-in-production` | At least 32 random characters in production |
| `PII_SALT` | development salt | HMAC salt for anonymized user ids. Changing it orphans existing hashes |
| `ENV` | `development` | `production` turns on the startup guards described in [Deployment](DEPLOYMENT.md) |
| `SIMULATE_RATE_LIMIT` | `60` | Async simulation requests per organization per minute |

See `.env.example` for the full list, including Kafka, Qdrant and Airflow settings.

### 3. Install Python dependencies

```bash
uv sync --extra dev
```

### 4. Install dashboard dependencies

```bash
cd dashboard && npm install && cd ..
```

## Running Locally

### Option A — Full Docker Compose stack (recommended)

Starts the infrastructure services: ZooKeeper, Kafka, Schema Registry, a Kafka metrics
exporter, PostgreSQL, Redis, Qdrant, Prometheus and Grafana. The API, worker, dashboard
and Airflow run on your machine, as in Option B.

```bash
docker compose up -d
```

Verify services are healthy:

```bash
docker compose ps
```

PostgreSQL and Redis have health checks and should show `healthy`. The others should show
`running`:

```
spb-zookeeper        running
spb-kafka            running
spb-schema-registry  running
spb-kafka-exporter   running
spb-postgres         healthy
spb-redis            healthy
spb-qdrant           running
spb-prometheus       running
spb-grafana          running
```

### Option B — Infrastructure only + local API

If you prefer to run the API outside Docker (faster iteration):

```bash
# Start only infrastructure services
docker compose up -d postgres redis qdrant kafka schema-registry

# Start API (reloads on file changes)
uv run uvicorn api.main:app --reload --port 8001

# Start ARQ worker (separate terminal)
uv run python -m api.worker

# Start dashboard dev server (separate terminal)
cd dashboard && npm run dev
```

### Access the services

| Service | URL | Credentials |
|---------|-----|-------------|
| **Dashboard** | http://localhost:5173 | — |
| **API (Swagger UI)** | http://localhost:8001/docs | — |
| **API (ReDoc)** | http://localhost:8001/redoc | — |
| **Grafana** | http://localhost:3000 | admin / changeme |
| **Prometheus** | http://localhost:9090 | — |
| **Qdrant UI** | http://localhost:6333/dashboard | — |
| **Airflow** (after [Airflow setup](#airflow-setup)) | http://localhost:8080 | Printed by `airflow standalone` |

## Database Migrations

Migrations are plain SQL files in `migrations/`. PostgreSQL runs them through
`docker-entrypoint-initdb.d`, but **only the first time it starts with an empty data
volume**. A new migration added later, or an existing volume, needs them applied by hand:

```bash
# Apply all migrations in order
for f in migrations/*.sql; do
  echo "Applying $f..."
  PGPASSWORD=changeme psql -h localhost -U spb_user -d synthetic_persona -f "$f"
done
```

Migration history:

| File | What it creates |
|------|----------------|
| `001_initial_schema.sql` | `users`, `segments`, `simulation_runs` |
| `002_behavioral_events.sql` | `behavioral_events` |
| `003_campaigns_and_sim_columns.sql` | `campaigns`, `campaign_variants`, scoring columns |
| `004_security_and_tenancy.sql` | `organizations`, `org_members`, `api_keys`, `audit_events`; adds `org_id` to all tenant tables |

All migrations are **idempotent** — safe to re-run.

## Airflow Setup

```bash
# Install Airflow dependencies (the lockfile resolves Airflow 3)
uv sync --extra airflow

# Initialize the metadata database, create an admin user and start every component
uv run airflow standalone
```

`airflow standalone` prints the admin username and a generated password on first start.
It is meant for local use only.

Available DAGs:

| DAG | Schedule | Description |
|-----|----------|-------------|
| `extract_segment_data` | Manual | Feature engineering for a segment, then an embedding stored in Qdrant |
| `run_simulation_pipeline` | Manual | Waits for Kafka lag, computes features, runs inference **with** behavioral aggregates |
| `variant_competition` | Manual | Runs several variants against one segment and ranks them |
| `drift_check` | Daily 03:00 UTC | Flags segments not retrained in 7 days |
| `hello_world` | Manual | Smoke test for the Airflow setup |

## Troubleshooting

**`docker compose up` fails with port conflict**
Another service is using port 5432, 6379, or 9092. Stop the conflicting service or change the host port in `docker-compose.yml`.

**`uv sync` fails with Python version error**
Ensure Python 3.11+ is active: `python --version`. Use `pyenv` or `mise` to manage versions.

**API returns 401 unexpectedly**
Check `AUTH_REQUIRED` in your `.env`. It defaults to `false` — if it's been set to `true`, you need a JWT token. Run `POST /auth/dev-token` to get one.

**Simulation stays `pending` indefinitely**
The ARQ worker is not running. Start it with `uv run python -m api.worker` in a separate terminal.

**WebSocket connection drops immediately**
In dev, the Vite proxy must be running. Confirm you're accessing the dashboard via `http://localhost:5173` (not directly at port 8001). The Vite config proxies `/ws` to `ws://localhost:8001`.
