"""Тесты уровня БД (Database + create_all).

Требуют живого PostgreSQL: если база недоступна (без локального сервера —
например, в изолированном CI), тесты пропускаются, а не падает.
"""

from __future__ import annotations

import pytest

from dsc_vfs_core.settings import AppSettings
from dsc_vfs_core.db import Database


def _database_available() -> bool:
    try:
        from sqlalchemy import text

        settings = AppSettings.load()
        db = Database(settings.database_url())
        with db.engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


DB_AVAILABLE = _database_available()


@pytest.mark.skipif(not DB_AVAILABLE, reason="PostgreSQL недоступен")
def test_database_ping_and_create_all():
    settings = AppSettings.load()
    db = Database(settings.database_url())
    assert db.ping() is True
    # Повторный create_all безопасен (IF NOT EXISTS).
    db.create_all()
    assert db.ping() is True
