# User guide

> Technical reference for [Synthetic Persona Sandbox](../README.md).

## Authentication

### Development (default)

With `AUTH_REQUIRED=false` (default), all requests are automatically authenticated as `dev-guest` with `admin` role. No token needed.

### Getting a dev JWT

With `AUTH_MODE=dev` (and `ENV` not `production`), you can issue a token manually:

```bash
curl -s -X POST http://localhost:8001/auth/dev-token \
  -H "Content-Type: application/json" \
  -d '{"email": "you@example.com", "role": "marketer"}' \
  | jq .access_token
```

Use the token in subsequent requests:

```bash
curl -H "Authorization: Bearer <token>" http://localhost:8001/segments
```

### API Keys

Create a long-lived API key (requires the admin role). `expires_days` is optional, from 1 to
365:

```bash
curl -s -X POST http://localhost:8001/auth/keys \
  -H "Content-Type: application/json" \
  -d '{"name": "My Integration Key", "role": "marketer", "expires_days": 90}'
```

The `raw_key` field in the response (format: `spb_...`) is shown **once only**. Use it via:

```bash
curl -H "X-API-Key: spb_..." http://localhost:8001/segments
```

### RBAC roles

| Role | Capabilities |
|------|-------------|
| `viewer` | Read segments, campaigns, simulation results |
| `analyst` | `viewer` + read audit log |
| `marketer` | `analyst` + create/edit segments, campaigns, run simulations, list API keys |
| `admin` | All permissions + manage members, create and revoke API keys, delete the organization's data |

## Running Your First Simulation

### Via the dashboard

1. Open http://localhost:5173.
2. Go to **Segments → New Segment** and define an audience (age, location, interests).
3. Go to **Campaigns**. Name the campaign and choose your segment.
4. Click **Add Variant** at least twice, each with different copy. For each variant, set
   **Success means** to what the campaign is after (purchase, click or sign-up). Optionally,
   fill in **Where it's seen**, for example "email subject line".
5. Click **Launch N Variants** and watch the progress bars update live.
6. Review the conversion scores in the results leaderboard.

Scores are for comparing variants and do not predict real conversion rates. See
[Evaluation](EVALUATION.md).

### Via the API

```bash
# 1. Create a segment
SEGMENT=$(curl -s -X POST http://localhost:8001/segments \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Gen Z Madrid",
    "description": "Urban 18-24, high digital engagement",
    "definition": {
      "age_range": {"min_age": 18, "max_age": 24},
      "geo": {"city": "Madrid", "country": "Spain"},
      "category_affinities": ["Fashion", "Electronics"],
      "purchase_history_days": 90
    }
  }')
SEGMENT_ID=$(echo $SEGMENT | jq -r .id)

# 2. Launch a simulation
curl -s -X POST http://localhost:8001/simulate/run \
  -H "Content-Type: application/json" \
  -d "{
    \"segment_id\": \"$SEGMENT_ID\",
    \"stimulus\": {
      \"type\": \"ad_copy\",
      \"headline\": \"Summer Drop — Limited Edition\",
      \"body_copy\": \"New collection just landed. Move fast.\",
      \"cta\": \"Shop Now\",
      \"goal\": \"purchase\"
    }
  }" | jq '{id, status}'
```

`goal` is `purchase` (default), `click` or `signup`. An optional `medium`, such as
`"email subject line"`, tells the model where the stimulus is seen.

The response is `202` with status `pending`. Poll `GET /simulate/runs/{id}`, or connect to
`ws://localhost:8001/ws/simulations/{id}`, until the status is `completed` or `failed`. A
run stays `pending` if the worker (`uv run python -m api.worker`) is not running.
