"""Apply the SQL migrations in migrations/ to the configured database.

Usage:
    python -m api.migrate

The deploy workflow runs this before each rollout. Every migration is written to
be safe to re-run, so all files are applied in name order each time. Files manage
their own transactions, so they run with autocommit on.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path

import psycopg2

logger = logging.getLogger(__name__)

MIGRATIONS_DIR = Path(
    os.getenv("MIGRATIONS_DIR", Path(__file__).resolve().parent.parent / "migrations")
)


def migration_files(directory: Path = MIGRATIONS_DIR) -> list[Path]:
    files = sorted(directory.glob("*.sql"))
    if not files:
        raise FileNotFoundError(f"No migrations found in {directory}")
    return files


def main() -> None:
    logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
    conn = psycopg2.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=int(os.getenv("POSTGRES_PORT", "5432")),
        dbname=os.getenv("POSTGRES_DB", "synthetic_persona"),
        user=os.getenv("POSTGRES_USER", "spb_user"),
        password=os.getenv("POSTGRES_PASSWORD", "changeme"),
    )
    conn.autocommit = True
    try:
        with conn.cursor() as cur:
            for path in migration_files():
                logger.info("Applying %s", path.name)
                cur.execute(path.read_text(encoding="utf-8"))
    finally:
        conn.close()
    logger.info("Migrations applied.")


if __name__ == "__main__":
    main()
