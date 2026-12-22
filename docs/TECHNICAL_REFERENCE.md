# Technical reference

> Technical reference for [Synthetic Persona Sandbox](../README.md).

## Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│  STREAMING LAYER                                                    │
│  Kafka + Schema Registry ← behavioral events (page views, purchases) │
│  Consumer → PostgreSQL (events) + Redis (profile state)             │
├─────────────────────────────────────────────────────────────────────┤
│  ORCHESTRATION LAYER                                                │
│  Airflow DAGs: extract_segment_data · run_simulation_pipeline       │
│                variant_competition · drift_check                    │
├─────────────────────────────────────────────────────────────────────┤
│  ML / AI LAYER                                                      │
│  Segment embeddings (sentence-transformers → Qdrant)                │
│  Persona inference (Claude claude-sonnet-4-6 via Anthropic API)     │
│  Conversion scorer (LLM likelihood + sentiment adjustment)          │
├─────────────────────────────────────────────────────────────────────┤
│  API LAYER                                                          │
│  FastAPI (async) · ARQ job queue · WebSocket progress stream        │
│  JWT + API key auth · RBAC (viewer/analyst/marketer/admin)          │
│  Multi-tenant data isolation by org_id                              │
├─────────────────────────────────────────────────────────────────────┤
│  DASHBOARD                                                          │
│  React 18 + TypeScript + Vite · Zustand · Recharts                  │
│  Campaign Launcher · Analytics · Segment Explorer · Admin           │
└─────────────────────────────────────────────────────────────────────┘
```

## Tech Stack

Versions are the minimums in `pyproject.toml` and `dashboard/package.json`, or the image
tags in `docker-compose.yml`. The lockfiles pin exact versions.

| Layer | Technology | Version |
|-------|-----------|---------|
| **Streaming** | Apache Kafka + Confluent Schema Registry | Confluent Platform 7.6.1 |
| **Orchestration** | Apache Airflow | 2.9+ (locked to 3.x) |
| **Vector store** | Qdrant | 1.9.7 |
| **Database** | PostgreSQL | 16 |
| **Cache / Queue** | Redis | 7.2 |
| **Backend API** | FastAPI + Uvicorn, Python 3.11 | 0.111+ |
| **Job queue** | ARQ (async Redis queue) | 0.26+ |
| **AI inference** | Anthropic Claude (`claude-sonnet-4-6`) | anthropic 0.40+, below 1.0 |
| **Embeddings** | `all-MiniLM-L6-v2` via sentence-transformers | 3.0+ |
| **Auth** | PyJWT (HS256) | 2.8+ |
| **Frontend** | React 18 + TypeScript + Vite, React Router | Node 20, React Router 7 |
| **State management** | Zustand | 4.5+ |
| **Charts** | Recharts | 3.11+ |
| **Observability** | Prometheus + Grafana; Loki config for Kubernetes | — |
| **Infrastructure** | Docker Compose (dev) · Kubernetes (prod) | — |
| **Package manager (Python)** | uv | latest |
| **Linter / type checker** | Ruff + mypy | 0.4+ / 1.10+ |

## Project Structure

```
synthetic-persona-sandbox/
│
├── api/                          # FastAPI backend
│   ├── auth/
│   │   ├── dependencies.py       # get_current_user, require() factory
│   │   ├── jwt_handler.py        # encode_token, decode_token, TokenClaims
│   │   └── rbac.py               # Permission enum, ROLE_PERMISSIONS
│   ├── models/
│   │   ├── campaign.py           # CampaignORM, CampaignVariantORM
│   │   ├── org.py                # OrganizationORM, OrgMemberORM, ApiKeyORM, AuditEventORM
│   │   ├── profile.py            # Real-time profile state schema
│   │   ├── segment.py            # SegmentORM + Pydantic schemas
│   │   └── simulation.py         # SimulationRunORM + Pydantic schemas
│   ├── routers/
│   │   ├── admin.py              # /admin — stats, demo seed and clear (refused in production)
│   │   ├── auth.py               # /auth — dev token, API key CRUD
│   │   ├── campaigns.py          # /campaigns — campaign + variant CRUD
│   │   ├── health.py             # /health — liveness probe
│   │   ├── org.py                # /org — members, audit log, GDPR deletion
│   │   ├── profiles.py           # /profiles — real-time user state (Redis)
│   │   ├── segments.py           # /segments — segment CRUD
│   │   ├── simulations.py        # /simulate — async + sync runs
│   │   └── ws.py                 # /ws — WebSocket progress stream
│   ├── services/
│   │   ├── audit.py              # log_event() — fire-and-forget audit writes
│   │   ├── cache.py              # Redis cache-aside layer (TTL strategy)
│   │   ├── db.py                 # SQLAlchemy async session, Base
│   │   ├── metrics.py            # Prometheus counters and histograms
│   │   ├── queue.py              # ARQ pool singleton + QueueDep
│   │   ├── rate_limiter.py       # Fixed-window rate limiter (60 req/min/org)
│   │   └── simulation_errors.py  # Error codes stored on failed runs
│   ├── workers/
│   │   └── simulation_worker.py  # ARQ job: persona inference, writes the result
│   ├── main.py                   # FastAPI app, middleware, router registration
│   ├── migrate.py                # Applies migrations/ (python -m api.migrate)
│   └── worker.py                 # Worker entry point (python -m api.worker)
│
├── dashboard/                    # React + TypeScript frontend
│   ├── src/
│   │   ├── components/           # Nav, Footer, SegmentCard, charts, etc.
│   │   ├── hooks/
│   │   │   ├── useSimulationProgress.ts  # WebSocket hook
│   │   │   └── useTheme.ts               # Light/dark toggle (dark mode has contrast issues)
│   │   ├── pages/
│   │   │   ├── AdminPage.tsx             # Stats, demo data seed and clear
│   │   │   ├── AnalyticsPage.tsx         # Charts, history table, variant compare
│   │   │   ├── CampaignLauncherPage.tsx  # 3-step campaign wizard
│   │   │   ├── DashboardPage.tsx         # Overview KPIs
│   │   │   ├── InfoPage.tsx              # About the platform
│   │   │   ├── LoginPage.tsx             # Dev login; SSO is not implemented
│   │   │   ├── SegmentBuilderPage.tsx    # Segment creation form
│   │   │   ├── SegmentDetailPage.tsx     # Persona Explorer
│   │   │   ├── SegmentsPage.tsx          # Segment list
│   │   │   └── SimulationResultsPage.tsx # Ranked leaderboard
│   │   ├── services/
│   │   │   └── api.ts            # Centralized API client
│   │   ├── store/
│   │   │   ├── authStore.ts      # JWT token + user, localStorage persistence
│   │   │   └── campaignStore.ts  # Campaign wizard state + results
│   │   └── styles/
│   │       └── tokens.css        # Design tokens (light + dark mode)
│   ├── tests/e2e/                # Playwright end-to-end tests
│   ├── .storybook/               # Storybook config
│   └── vite.config.ts
│
├── ingestion/                    # Kafka consumers and producers
│   ├── consumers/                # Write events to PostgreSQL + Redis
│   ├── producers/                # Simulate behavioral event streams
│   ├── anonymizer.py             # PII anonymization before storage
│   └── schemas/                  # Avro schemas (.avsc)
│
├── orchestration/
│   └── dags/
│       ├── extract_segment_data.py       # Pull + embed segment behavioral data
│       ├── run_simulation_pipeline.py    # Segment → inference → store results
│       ├── variant_competition.py        # Run N variants, rank by score
│       └── drift_check.py               # Flag stale segments (> 7 days)
│
├── ml/
│   ├── segment_models/
│   │   ├── embedding_service.py  # sentence-transformers → Qdrant upsert
│   │   ├── feature_engineering.py
│   │   ├── qdrant_setup.py       # Collection management
│   │   └── segment_schema.py     # Pydantic segment definition schema
│   ├── synthetic_data/
│   │   ├── claude_client.py      # Anthropic client with disk cache + retry
│   │   ├── conversion_scorer.py  # 0–1 score from LLM output features
│   │   ├── persona_context_builder.py  # Build system prompt from segment
│   │   ├── persona_inference.py  # Claude inference → PersonaResponse
│   │   └── stimulus_schema.py    # AdCopyStimulus | PriceChangeStimulus | PromoStimulus
│   └── evaluation/
│       ├── drift_detector.py     # Flags segments not retrained in 7 days (an age check)
│       └── holdout_evaluator.py  # AUC evaluation against holdout set
│
├── scripts/
│   ├── evaluate_upworthy.py      # Evaluation against real headline A/B tests
│   ├── run_behavioral_consumer.py
│   └── run_fixture_producer.py
│
├── migrations/                   # PostgreSQL migration SQL files (idempotent)
│   ├── 001_initial_schema.sql
│   ├── 002_behavioral_events.sql
│   ├── 003_campaigns_and_sim_columns.sql
│   └── 004_security_and_tenancy.sql
│
├── tests/
│   ├── unit/                     # Fast, no external dependencies
│   ├── integration/              # Require PostgreSQL + Redis
│   │   ├── test_pipeline.py      # Kafka → Redis → API flow
│   │   ├── test_simulation_pipeline.py
│   │   └── test_regression.py    # Full regression suite (Sprint 10)
│   └── load/
│       └── locustfile.py         # Load test: 20 concurrent simulations
│
├── infra/
│   ├── docker/
│   │   ├── Dockerfile.api        # Python 3.11-slim + uv (matches CI); API and worker
│   │   ├── Dockerfile.dashboard  # Node 20 builder → nginx:1.31-alpine
│   │   ├── nginx.conf
│   │   ├── prometheus.yml
│   │   └── grafana/              # Pre-provisioned dashboards
│   ├── k8s/
│   │   ├── api-deployment.yaml   # HPA, readOnlyRootFilesystem, blue/green slot
│   │   ├── dashboard-deployment.yaml
│   │   ├── worker-deployment.yaml
│   │   ├── hpa.yaml              # HorizontalPodAutoscaler v2
│   │   ├── ingress.yaml          # TLS + cert-manager + security headers
│   │   ├── configmap.yaml
│   │   ├── secrets-template.yaml
│   │   ├── monitoring/           # ServiceMonitor, PrometheusRule SLO alerts, Loki
│   │   └── backup/               # pg_dump CronJob → S3
│   └── terraform/                # Cloud environment definitions (dev/staging/prod)
│
├── docs/                         # See "Documentation" above
│   ├── screenshots/
│   ├── api/  guides/  release/  security/
│
├── .github/workflows/
│   ├── ci.yml                    # Lint, type-check, unit + integration tests
│   ├── codeql.yml                # Static security analysis
│   └── deploy.yml                # Build → staging → integration → production (blue/green)
│
├── docker-compose.yml            # Full local stack
├── pyproject.toml                # Python dependencies + tooling config
└── LICENSE
```

## Key Design Decisions

- **Inference is asynchronous.** The API returns 202 and a worker calls Claude, so API latency does not depend on LLM latency.
- **Identifiers are anonymized at ingestion.** User ids are HMAC-hashed and IPs truncated. Segment names and stimulus text are user input and reach the LLM as written.
- **Tenancy is enforced in application code** by filtering on `org_id`; PostgreSQL row-level security is not used.
- **Completed runs are cached** in Redis for 24 hours.
- **Rate limiting is per organization**, 60 requests per minute on `POST /simulate/run`.

More in [Architecture](ARCHITECTURE.md).

## API Overview

| Resource | Endpoints |
|----------|-----------|
| **Auth** | `POST /auth/dev-token` · `POST/GET/DELETE /auth/keys` |
| **Org** | `GET /org` · `GET/POST/DELETE /org/members` · `GET /org/audit` · `DELETE /org/data` |
| **Segments** | `POST/GET /segments` · `GET/PUT/DELETE /segments/{id}` |
| **Simulations** | `POST /simulate/run` (async) · `POST /simulate/run/sync` · `GET /simulate/runs` · `GET /simulate/runs/{id}` |
| **Campaigns** | `POST/GET /campaigns` · `GET/PUT/DELETE /campaigns/{id}` · `POST/GET /campaigns/{id}/variants` · `DELETE /campaigns/{id}/variants/{vid}` |
| **Profiles** | `GET /profiles/{user_id}/state` |
| **Admin** | `GET /admin/stats` · `POST /admin/seed` · `DELETE /admin/clear` (seed and clear are refused when `ENV=production`) |
| **WebSocket** | `ws://.../ws/simulations/{run_id}` |
| **Health** | `GET /health` · `GET /metrics` |

Full reference: [`docs/api/README.md`](api/README.md)
Interactive: http://localhost:8001/docs

## Observability

| Tool | URL | What it shows |
|------|-----|---------------|
| **Grafana** | http://localhost:3000 | API latency, simulation throughput, Kafka consumer lag |
| **Prometheus** | http://localhost:9090 | Raw metrics: `spb_api_request_latency_seconds`, `spb_simulation_requests_total`, `spb_simulation_errors_total`, `spb_simulation_latency_seconds`, `spb_simulation_queue_depth` |
| **API `/metrics`** | http://localhost:8001/metrics | Prometheus scrape endpoint |

SLO targets (production alerts in `infra/k8s/monitoring/slo-alerts.yaml`):
- 99.5% of API requests under 2 seconds
- Simulation failure rate under 2%

`tests/unit/test_alert_rules.py` checks that every alert rule queries a metric and bucket
the API actually exports.
