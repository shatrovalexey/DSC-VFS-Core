# dsc-vfs-core

Ядро децентрализованного хранилища данных — вынесено из веб-приложения
**dsc-vfs-solvent** как самостоятельная библиотека, пригодная для переиспользования
в GUI-приложении (PySide6), CLI-адаптере или другом интерфейсе.

Ядро является «движком»: модели данных, ORM, репозитории, абстракции
хранилищ, шифрование, безопасность, фоновые worker-процессы. **HTTP/FastAPI
здесь не живёт** — интерфейс строится отдельно и вызывает ядро.

## Состав ядра

| Модуль | Назначение |
| --- | --- |
| `dsc_vfs_core.models` | ORM-модели SQLAlchemy 2.0 (User, Account, FileItem, FileNode, Folder, UploadTask, …) |
| `dsc_vfs_core.db` | `Database` (движок, фабрика сессий, переподключение) + `Repos` (репозитории всех доменов) |
| `dsc_vfs_core.repos` | Репозитории: users, accounts, files, folders, nodes, tasks, tokens, codes, certs, shares |
| `dsc_vfs_core.settings` | `AppSettings` (pydantic): БД, ключи, TLS, SMTP, логирование, пул загрузок, лимиты |
| `dsc_vfs_core.crypto` | Шифрование: Argon2id (пароли), AES-256-GCM (части), RSA-OAEP (ключи пользователей) |
| `dsc_vfs_core.auth` | Регистрация, коды e-mail, вход, смена/восстановление пароля, удаление аккаунта |
| `dsc_vfs_core.keyring` | `UserKeyStore` — хранитель ключей пользователей (локальный режим) |
| `dsc_vfs_core.keyring_server` | `KeyRingClient` — изолированный key-ring-процесс (IPC) для безопасного хранения ключей |
| `dsc_vfs_core.hooks` | `ExtensionRegistry` — реестр точек расширения ядра (http_open) |
| `dsc_vfs_core.log` | Централизованное логирование (stdout + ротация в файл) |
| `dsc_vfs_core.mailer` | Отправка писем (SMTP или лог-режим) |
| `dsc_vfs_core.mtls` | `MTLSStore` — CA, выпуск клиентских сертификатов (mTLS) |
| `dsc_vfs_core.tls` | `ensure_certificate` — самоподписанный серверный сертификат (HTTPS) |
| `dsc_vfs_core.storage` | Абстракция хранилищ + драйверы: FTP/FTPS/SFTP/IMAP/WebDAV/S3/VK/SMB |

## Публичный API

```python
from dsc_vfs_core.settings import AppSettings
from dsc_vfs_core.db import Database

settings = AppSettings.load()          # config/settings.json + env + дефолты
db = Database(settings.database_url()) # движок + Repos
db.create_all()
```

Далее — любой интерфейс поверх ядра:

```python
from dsc_vfs_core.storage.manager import StorageManager
from dsc_vfs_core.storage.factory import build_driver

manager = StorageManager(db, settings)
driver = build_driver(account)   # зависимости хранилищ — через factory
```

## Установка

```bash
# Из каталога этого репозитория:
pip install -e .
```

Требования: Python >= 3.11, PostgreSQL. Зависимости (pydantic, sqlalchemy,
psycopg[binary], pycryptodome, paramiko, smbprotocol, argon2-cffi,
cryptography) ставятся автоматически через pip.

## Для GUI-приложения (PySide6)

Ядро не зависит от FastAPI/uvicorn/веба. Для GUI типичный путь:

1. `pip install dsc-vfs-core` (или `pip install -e .` из этого каталога).
2. Собрать `AppSettings` (файл config или env-переменные).
3. Создать `Database`, `StorageManager`, `KeyRingClient` (если нужно).
4. Подключить виджеты к нативным API ядра (auth/crypto/storage/repos).

Подробности — в `docs/`.

## Известные точки расширения

- `dsc_vfs_core.hooks.hooks` — глобальный `ExtensionRegistry`; хук
  `http_open(request, timeout=None, **kw)`. Расширение подключает
  собственную реализацию транспорта (прокси/канал/etc.) через
  `hooks.set_http_open(callable)`. Конкретная реализация — в
  `_bootstrap_extension` вызывающей стороны, не в ядре.
- `settings.extension` (env `EXTENSION`) — имя модуля-расширения с функцией
  `register(hooks, settings)`; ядро не знает о конкретном расширении.

## build/install

```bash
python -m build               # sdist + wheel
pip install dist/dsc_vfs_core-*.whl
```

## Лицензия

Freeware.
