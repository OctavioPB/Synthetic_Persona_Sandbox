"""The migration runner the deploy workflow calls (python -m api.migrate)."""

from __future__ import annotations

from pathlib import Path

import pytest

from api.migrate import MIGRATIONS_DIR, migration_files


def test_repository_migrations_are_found_in_name_order() -> None:
    names = [p.name for p in migration_files(MIGRATIONS_DIR)]
    assert names == sorted(names)
    assert names[0].startswith("001_")


def test_empty_directory_is_an_error(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        migration_files(tmp_path)
