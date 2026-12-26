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
| `dsc_vfs_core.crypto` | Шифрование: Argon2id (пароли), AES-256-GCM (части), RSA-OAEP (ключи пользователей); потоковый XOR-фильтр (см. ниже) |
| `dsc_vfs_core.storage` | Абстракция хранилищ + драйверы: FTP/FTPS/SFTP/IMAP/WebDAV/S3/VK/SMB |
| `dsc_vfs_core.auth` | Регистрация, коды e-mail, вход, смена/восстановление пароля, удаление аккаунта |
| `dsc_vfs_core.keyring` | `UserKeyStore` — хранитель ключей пользователей (локальный режим) |
| `dsc_vfs_core.keyring_server` | `KeyRingClient` — изолированный key-ring-процесс (IPC) для безопасного хранения ключей |
| `dsc_vfs_core.hooks` | `ExtensionRegistry` — реестр точек расширения ядра (http_open) |
| `dsc_vfs_core.log` | Централизованное логирование (stdout + ротация в файл) |
| `dsc_vfs_core.mailer` | Отправка писем (SMTP или лог-режим) |
| `dsc_vfs_core.mtls` | `MTLSStore` — CA, выпуск клиентских сертификатов (mTLS) |
| `dsc_vfs_core.tls` | `ensure_certificate` — самоподписанный серверный сертификат (HTTPS) |

## Потоковый фильтр частей (SF01)

Перед AES-256-GCM каждая часть дополнительно XOR-кодируется потоком: ключ —
`sha1(логин пользователя)` (логин = `User.username`, т.е. адрес электронной
почты), offset — `position * chunk_size` (абсолютная позиция чанка в файле).
Для отфильтрованных payload первые 4 байта магии (`GCM1`) заменяются на маркер
`SF01`; при расшифровке маркер восстанавливается и payload разбирается как
обычный GCM1, после чего применяется XOR-раскодирование. Старые файлы (`GCM1`/
`CFB`, без маркера) читаются без фильтра без изменений.

Ключ фильтра — обфускация, а **не защита**: он воспроизводится по известному
логину. Аутентифицированная защита по-прежнему обеспечивается AES-256-GCM с
AAD (`file_id:position`). Человеческие логи не логируются; при отсутствии
ключа (пользователь удалён/не найден) чтение SF01-частей отклоняется явной
ошибкой.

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

## Скрипты и тесты

Ядро имеет собственные скрипты и тесты:

- `scripts/run-tests.sh` — запуск тестов `tests/` (поднимает .venv, ставит
  pytest; `test_db.py` пропускается, если PostgreSQL недоступен).
- `scripts/run-runtime.sh` — запуск рантайм-ядра (без HTTP-сервера):
  загружает настройки, ключи, TLS, схему БД, запускает worker и key-ring.
- `scripts/README.md` — описание скриптов.

```sh
scripts/run-tests.sh           # полный прогон собственных тестов
scripts/run-runtime.sh --check # проверка готовности рантайма
```

## build/install

```bash
python -m build               # sdist + wheel
pip install dist/dsc_vfs_core-*.whl
```

## Лицензия

Лицензия Шатрова Алексея Сергеевича (см. [LICENSE.pdf](https://github.com/shatrovalexey/DSC-VFS-Web/blob/main/LICENSE.pdf)).

Программный продукт «Децентрализованное невидимое хранилище», все версии.

- **Тип лицензии:** бесплатно для личного использования / коммерческое использование требует лицензии
- **Правообладатель:** Шатров Алексей Сергеевич
- **Контакт:** mail@ashatrov.ru

**Личное использование (разрешено):** установка, копирование, распространение в
неизменном виде с указанием правообладателя — для личных, некоммерческих,
образовательных и домашних целей, без ограничения по территории и сроку.

**Коммерческое использование (только с отдельным письменным соглашением):**
любое использование, прямо или косвенно направленное на извлечение дохода
(бизнес-процессы, интеграция в продукты, поставка как услуг, рабочие цели
сотрудников), требует отдельного лицензионного договора с правообладателем
до начала использования (mail@ashatrov.ru).

Продавать ПО, менять код, дизассемблировать, удалять знаки охраны авторского
права — без письменного согласия правообладателя запрещено. Программное
обеспечение предоставляется «как есть» (AS IS), без гарантий; ответственность
правообладателя за ущерб ограничена. Применяется законодательство РФ.

© Шатров Алексей Сергеевич. Все права защищены.
