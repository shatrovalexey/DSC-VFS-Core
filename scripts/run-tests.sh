#!/bin/sh
# Запуск собственных тестов ядра core в изолированном виртуальном окружении.
#
# Скрипт поднимает .venv в корне репозитория (если его ещё нет), устанавливает
# core в editable-режиме и pytest, затем запускает тесты. Тесты не требуют
# живого PostgreSQL (test_db.py пропускается, если база недоступна).
#
# Переменная VENV позволяет указать уже существующее окружение
# (например, то, где core уже установлен editable).
#
# Использование:
#   scripts/run-tests.sh           # штатный прогон
#   scripts/run-tests.sh -k crypto # только тесты по ключевому слову
#   scripts/run-tests.sh -v        # подробный вывод
#   VENV=/path/to/venv scripts/run-tests.sh   # с внешним venv
set -eu

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

VENV="${VENV:-$ROOT/.venv}"
PY="$VENV/bin/python"

if [ ! -x "$PY" ]; then
    echo "Создание виртуального окружения: $VENV"
    python3 -m venv "$VENV"
fi

"$PY" -m pip install --quiet --upgrade pip
"$PY" -m pip install --quiet -e "$ROOT" pytest

exec "$PY" -m pytest "$@"
