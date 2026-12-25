#!/bin/sh
# Запуск рантайм-ядра dsc-vfs-core (без HTTP-сервера).
#
# Скрипт не поднимает HTTP/FastAPI — рантайм ядра предоставляется здесь, а
# интерфейс (веб/GUI/CLI) строится вызывающей стороной. Этап:
#   1. загружает настройки (config/settings.json + env + дефолты);
#   2. создаёт каталоги данных, RSA-ключи, master-ключ и TLS-сертификат;
#   3. создаёт схему БД (CREATE TABLE IF NOT EXISTS);
#   4. запускает worker для операций с частями файлов (всегда);
#   5. запускает изолированный key-ring-процесс (если включён).
#
# Для реального запуска веб-приложения — вызывающая сторона (например,
# api/deps.py веб-проекта) запускает uvicorn отдельно.
#
# Использование:
#   scripts/run-runtime.sh          # запуск рантайма и ожидание
#   scripts/run-runtime.sh --check  # только проверка готовности, без ожидания
set -eu

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

VENV="$ROOT/.venv"
PY="$VENV/bin/python"

if [ ! -x "$PY" ]; then
    echo "Виртуальное окружение не найдено ($VENV)." >&2
    echo "Сначала запустите scripts/run-tests.sh — он создаст .venv и поставит core." >&2
    exit 1
fi

MODE="${1:-run}"

"$PY" - "$ROOT" "$MODE" <<'PY'
import sys
from pathlib import Path

root = Path(sys.argv[1])
mode = sys.argv[2]

from dsc_vfs_core.settings import AppSettings
from dsc_vfs_core.db import Database
from dsc_vfs_core.log import setup_logging, get_logger
from dsc_vfs_core.keyring_server import KeyRingClient
from dsc_vfs_core.storage.worker import ChunkWorkerClient

log = get_logger("dsc_vfs_core.runtime")

settings = AppSettings.load()
setup_logging(settings.log_level, settings.log_file)

log.info("Старт рантайм-ядра dsc-vfs-core")
settings.ensure_dirs()
settings.ensure_rsa_keys()
settings.ensure_master_key()
settings.ensure_tls_certificate()

db = Database(settings.database_url())
db.create_all()
log.info("Схема БД готова")

# Worker для операций с частями файлов (всегда).
worker = ChunkWorkerClient(settings)
worker.start()
log.info("Worker для частей запущен")

# Изолированный key-ring — если включён.
keyring = None
if settings.keyring_enabled:
    keyring = KeyRingClient(settings)
    keyring.start()
    log.info("Key-ring запущен")

if mode == "--check" or mode == "check":
    log.info("Проверка пройдена: рантайм готов")
    # Не оставляем процессы — просто проверяем готовность.
    worker.stop()
    if keyring is not None:
        keyring.stop()
    raise SystemExit(0)

log.info("Рантайм готов. Процесс удерживается (worker + key-ring).")
log.info("Для остановки — Ctrl-C.")
try:
    import time

    while True:
        time.sleep(3600)
except KeyboardInterrupt:
    pass
finally:
    log.info("Остановка рантайма...")
    worker.stop()
    if keyring is not None:
        keyring.stop()
PY
