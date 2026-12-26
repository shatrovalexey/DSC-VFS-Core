# Использование dsc-vfs-core

Ядро — библиотека; вызывающая сторона строит интерфейс поверх неё.

## Основное назначение

Файл делится на части; каждая часть шифруется своим ключом и размещается
на произвольном аккаунте; при скачивании части качаются параллельно и
собираются по порядку.

## Установка

```bash
pip install -e /path/to/dsc-vfs-core    # из каталога репозитория
```

Или через git (без build):
```
pip install -e ./dsc-vfs-core
```

Требования: Python >= 3.11, PostgreSQL.

## Старт

```python
from dsc_vfs_core.settings import AppSettings
from dsc_vfs_core.db import Database

settings = AppSettings.load()
settings.ensure_dirs()
settings.ensure_rsa_keys()
settings.ensure_master_key()
settings.ensure_tls_certificate()

db = Database(settings.database_url())
db.create_all()
```

## Скрипты и тесты

Ядро имеет собственные скрипты в каталоге `scripts/`:

- `scripts/run-tests.sh` — собственные тесты ядра (создаёт .venv, ставит
  pytest, прогоняет `tests/`). Без живого PostgreSQL test_db.py пропускается.
- `scripts/run-runtime.sh` — запуск рантайм-ядра (без HTTP-сервера):
  загрузка настроек, ключи/TLS, схема БД, worker и key-ring. Ключ
  `--check` — только проверка готовности.
- `scripts/README.md` — описание скриптов.

## Хранилища

```python
from dsc_vfs_core.storage.factory import build_driver
from dsc_vfs_core.storage.manager import StorageManager

driver = build_driver(account)            # FTP/SFTP/IMAP/WebDAV/S3/VK/SMB
manager = StorageManager(db, settings)
```

## Файлы: загрузка и чтение

Ядро не делает фоновых загрузок само — это дело вызывающей стороны.
Типичный путь (как в web-приложении): создать `UploadTask`, запустить
потоковый воркер, каждую часть кладу через `build_driver(...)` /
`manager.store_part(...)`.

## Ключи и шифрование

```python
from dsc_vfs_core import crypto

key_cipher = crypto.wrap_user_key(user_key, password)
user_key = crypto.unwrap_user_key(key_cipher, password)
```

Перед шифрованием каждой части файлов применяется потоковый фильтр
(обфускация, не защита): часть XOR-кодируется ключом
`sha1(User.username)` с offset `position * chunk_size`, а первые 4 байта
магии payload (`GCM1`) заменяются на маркер `SF01`. При расшифровке маркер
восстанавливается и применяется XOR-раскодирование. Старые файлы (`GCM1`/
`CFB`) читаются без фильтра. Ключ фильтра формируется из логина пользователя
(email) внутри `StorageManager` — ему не нужно знать о зашифрованных паролях
аккаунтов; при недоступном ключе вызов отклоняется явной ошибкой.

Для безопасного хранения ключей (изоляция от основного процесса):
```python
from dsc_vfs_core.keyring_server import KeyRingClient

client = KeyRingClient(settings)
client.start()   # daemon-процесс с секретами
# ...
client.stop()
```

## Расширения (хуки)

```python
from dsc_vfs_core.hooks import hooks

def my_transport(request, timeout=None, **kwargs):
    return my_opener.open(request, timeout=timeout)

hooks.set_http_open(my_transport)
```

Или указать модуль в настройке `extension` (env `EXTENSION`) — он будет
лениво импортирован при старте, вызывающим кодом должен быть `register(hooks, settings)`.

## Для GUI-проекта (PySide6)

1. `pip install dsc-vfs-core` (или `-e` из каталога).
2. `AppSettings` с вашим `config/settings.json` или env-переменными.
3. `Database` + `StorageManager` + `KeyRingClient` (если нужны).
4. Показывайте состояния/данные через свои виджеты — ядро не рендерит.

См. [`architecture.md`](architecture.md) и [`prompt.txt`](../prompt.txt).
