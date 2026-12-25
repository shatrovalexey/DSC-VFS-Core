"""Общие фикстуры для собственных тестов ядра core.

Тесты не требуют живого PostgreSQL: все криптографические проверки,
настройки, хуки и логгинг — чистые модули без внешних сервисов.
Тесты БД отделены в ``test_db.py`` и пропускаются, если PostgreSQL недоступен.
"""

from __future__ import annotations

import pytest

from dsc_vfs_core.settings import AppSettings


@pytest.fixture
def tmp_settings(tmp_path):
    """Настройки в временном каталоге — не трогают реальный ``data/``."""
    return AppSettings(
        data_dir=tmp_path / "data",
        config_file=tmp_path / "config" / "settings.json",
        log_file=tmp_path / "data" / "logs" / "dsc_vfs_core.log",
        log_level="WARNING",
    )
