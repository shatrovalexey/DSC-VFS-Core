"""Тесты централизованного логирования."""

from __future__ import annotations

import logging

from dsc_vfs_core.log import setup_logging, get_logger


def test_setup_logging_returns_core_logger():
    logger = setup_logging("WARNING")
    assert isinstance(logger, logging.Logger)
    assert logger.name == "dsc_vfs_core"


def test_get_logger_returns_named_logger():
    assert get_logger("custom.name").name == "custom.name"


def test_setup_logging_idempotent():
    """Повторный вызов не дублирует обработчики."""
    root = logging.getLogger()
    before = len(root.handlers)
    setup_logging("INFO")
    after_first = len(root.handlers)
    setup_logging("INFO")
    after_second = len(root.handlers)
    # Конфигурация выполняется один раз; повторный вызов не добавляет
    # новые обработчики к корневому логгеру.
    assert after_first == after_second
    # (при первом вызове может добавиться файловый обработчик — это нормально)


def test_setup_logging_sets_level():
    logger = setup_logging("DEBUG")
    assert logging.getLogger().level == logging.DEBUG
    assert logger.name == "dsc_vfs_core"
