"""dsc-vfs-core — ядро децентрализованного хранилища.

Ядро предназначено для переиспользования: GUI (PySide6), ещё один веб-фронт,
CLI-адаптеры и т.п. Не содержит HTTP/FastAPI и веб-интерфейса — только
модели, БД, хранилища, безопасность и фоновые процессы.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

_PYPROJECT = Path(__file__).resolve().parents[2] / "pyproject.toml"


@lru_cache(maxsize=1)
def _get_version() -> str:
    """Версия из единого источника (pyproject.toml), с запасным значением."""
    import tomllib

    try:
        with _PYPROJECT.open("rb") as f:
            return tomllib.load(f)["project"]["version"]
    except Exception:
        try:
            from importlib.metadata import version

            return version("dsc-vfs-core")
        except Exception:
            return "0.1.0"


__version__ = _get_version()
