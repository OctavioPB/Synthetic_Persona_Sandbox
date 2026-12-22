# Production deployment

> Technical reference for [Synthetic Persona Sandbox](../README.md).

## Building for Production

### Docker images

```bash
# API image
docker build -f infra/docker/Dockerfile.api -t spb-api:latest .

# Dashboard image (multi-stage: build → nginx)
docker build -f infra/docker/Dockerfile.dashboard -t spb-dashboard:latest .
```

### Environment variables for production

| Variable | Required | Notes |
|----------|----------|-------|
| `ANTHROPIC_API_KEY` | Yes | Production key with appropriate rate limits |
| `JWT_SECRET` | Yes | Min 32 chars, cryptographically random |
| `POSTGRES_PASSWORD` | Yes | Strong password, not `changeme` |
| `PII_SALT` | Yes | Secret HMAC salt for anonymized user ids. Rotating it orphans existing hashes |
| `REDIS_PASSWORD` | Yes | Redis is the job queue and the rate limiter |
| `AUTH_REQUIRED` | Yes | Set to `true` |
| `AUTH_MODE` | Yes | Set to `production` (anything other than `dev` disables the dev-token endpoint) |
| `ENV` | Yes | Set to `production` |

With `ENV=production`:
- the API refuses to start if `JWT_SECRET` is a known default or shorter than 32 characters;
- ingestion refuses to start if `PII_SALT` is the development salt;
- `POST /auth/dev-token`, `POST /admin/seed` and `DELETE /admin/clear` are disabled.

The production and staging values live in `infra/k8s/configmap.yaml`. Staging runs with
`AUTH_REQUIRED=false` and `AUTH_MODE=dev`, so keep it off the public internet.

## Deployment (Kubernetes)

The manifests deploy the API, worker and dashboard only. PostgreSQL, Redis, Kafka and
Qdrant must already run in the cluster at the hosts named in `infra/k8s/configmap.yaml`
(for example `postgres.spb.svc.cluster.local`).

Migrations are applied by `python -m api.migrate`, which runs every file in
`migrations/` in name order. They are all safe to re-run. The deploy workflow runs this
from the API image before each rollout. To run it by hand:

```bash
kubectl run spb-migrate --rm -i --restart=Never -n spb \
  --image=ghcr.io/<owner>/spb-api:<tag> \
  --env-from=configmap/spb-config --env-from=secret/spb-secrets \
  -- python -m api.migrate
```

The API image carries `api/`, `ml/`, `ingestion/` and `migrations/`, and puts its
virtualenv on `PATH`. Run commands in it directly, not through `uv run`: uv writes to its
cache on start, which fails on the API pod's read-only root filesystem.

Apply the manifests in order:

```bash
# 1. Namespace + ConfigMap + Secrets
kubectl apply -f infra/k8s/namespace.yaml
kubectl apply -f infra/k8s/configmap.yaml
# Create the secret from your vault / CI secrets (never commit real values):
kubectl create secret generic spb-secrets -n spb \
  --from-literal=ANTHROPIC_API_KEY=$ANTHROPIC_API_KEY \
  --from-literal=POSTGRES_PASSWORD=$POSTGRES_PASSWORD \
  --from-literal=JWT_SECRET=$JWT_SECRET \
  --from-literal=PII_SALT=$PII_SALT \
  --from-literal=REDIS_PASSWORD=$REDIS_PASSWORD

# 2. Application deployments
kubectl apply -f infra/k8s/api-deployment.yaml
kubectl apply -f infra/k8s/worker-deployment.yaml
kubectl apply -f infra/k8s/dashboard-deployment.yaml

# 3. Autoscaling
kubectl apply -f infra/k8s/hpa.yaml

# 4. Ingress (requires cert-manager and nginx-ingress-controller)
kubectl apply -f infra/k8s/ingress.yaml

# 5. Monitoring
kubectl apply -f infra/k8s/monitoring/

# 6. Backup
kubectl apply -f infra/k8s/backup/pg-backup-cronjob.yaml
```

The CI/CD pipeline (`.github/workflows/deploy.yml`) automates this:
- **Push to `main`** → builds images, deploys to staging, runs integration tests
- **Push a `v*.*.*` tag** → also deploys to production, after a manual approval on the
  `production` GitHub environment
- **Production deploy fails** → the workflow rolls production back. It does not run when an
  earlier job fails, such as an image build on a `main` push.

The API image uses the same Python version as CI (3.11). Change both together, and only
once the locked dependencies publish wheels for the new version.
