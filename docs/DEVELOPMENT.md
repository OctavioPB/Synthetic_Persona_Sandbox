# Testing and contributing

> Technical reference for [Synthetic Persona Sandbox](../README.md).

## Testing

```bash
# Unit tests (no external services needed)
uv run pytest tests/unit/ -v

# Integration regression suite (PostgreSQL with migrations applied, and Redis)
uv run pytest tests/integration/test_regression.py -v --tb=short

# Full integration suite (also needs Kafka and the rest of the stack)
uv run pytest tests/integration/ -v

# Load test (20 concurrent users)
uv run locust -f tests/load/locustfile.py --headless \
  -u 20 -r 5 --run-time 60s --host http://localhost:8001
```

### Frontend tests

```bash
cd dashboard

# TypeScript type check
npm run type-check

# ESLint
npm run lint

# Storybook (component development)
npm run storybook

# Playwright E2E tests (requires dev server running)
npm run dev &
npm run e2e
```

For throwaway test containers on separate ports, and the Windows `127.0.0.1` note, see
[Engineering](ENGINEERING.md#running-the-integration-tests-locally).

## Contributing

1. Create a branch: `git checkout -b feat/my-feature`
2. Follow the conventions in [Engineering](ENGINEERING.md)
3. Run the unit tests (`uv run pytest tests/unit/`) and, if you touched the API or the
   database, the integration regression suite
4. Run the same checks as CI: `uv run ruff check . && uv run ruff format --check . && uv run mypy api/ ingestion/ ml/`,
   plus `npm run lint && npm run type-check` in `dashboard/` for frontend changes
5. Open a PR against `main`
