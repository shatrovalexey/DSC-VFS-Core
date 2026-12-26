# Архитектура dsc-vfs-core

Ядро — библиотека, из которой собираются любые интерфейсы (веб, GUI, CLI).
Оно не содержит HTTP/FastAPI и не знает о том, как вызывается.

## Основное назначение

Файл делится на части; каждая часть шифруется своим ключом и размещается
на произвольном аккаунте; при скачивании части качаются параллельно и
собираются по порядку.

## Слои

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   интерфейс     │───▶│   core (this)   │───▶│  PostgreSQL     │
│ (web / GUI/CLI) │    │                 │    │  хранилища      │
└─────────────────┘    │ models / repos  │    │ FTP/IMAP/WebDAV │
                       │ storage (drivers)│   │ S3/VK/SMB       │
                       │ crypto / auth   │    └─────────────────┘
                       │ keyring / tls   │
                       └─────────────────┘
```

Ядро само изолирует только:
- данные (ORM-модели, репозитории);
- хранилища (абстракция + драйверы);
- шифрование/ключи (crypto, keyring);
- фоновые процессы (storage/worker.py, keyring_server.py);
- TLS/mTLS (самоподписанный серверный сертификат, CA выпуска клиентов).

Ядро НЕ ДЕЛАЕТ:
- HTTP-сервер (FastAPI/uvicorn) — оставлено вызывающему слою;
- REST-эндпоинты и сериализацию ответов;
- роутинг интерфейса, веб-интерфейс, статические ассеты.

## Модули

### `models`
SQLAlchemy 2.0: `Base` (дескл. метаданные), `User`, `Account`, `FileItem`,
`FileNode`, `Folder`, `UploadTask`, `AuthToken`, `VerificationCode`, `LoginChallenge`,
`ClientCertificate`, `PublicLink`, `ShareDownload`, `UploadLog`, `ExtensionName`? —
полный список в `models.py`. Время хранения — timezone-aware UTC.

### `db`
`Database` — движок SQLAlchemy + связка сессий + репозитории (`Repos`).
`create_all()` создаёт отсутствующие таблицы.

### `repos/`
Тонкие репозитории над `Database.session()`. Каждый отвечает за одну
доменную таблицу: `users` (User), `accounts` (Account), `files` (FileItem),
`folders` (Folder), `nodes` (FileNode, UploadLog), `tasks` (UploadTask),
`tokens` (AuthToken), `codes` (VerificationCode, LoginChallenge),
`certs` (ClientCertificate), `shares` (PublicLink, ShareDownload).

### `settings`
`AppSettings` (pydantic). Источники: `config/settings.json` или путь из env
`DSC_VFS_CONFIG`, затем env-переменные (DB_*, API_*, SMTP_*, LOG_*, EXTENSION, …).
Управляет TLS-сертификатом (самоподписанный), master-ключом, RSA-парой.

### `crypto`
- Пароли: Argon2id (соль + дайджест, параметры в строке); поддержка устаревших HMAC.
- Части файлов: AES-256-GCM (зашифрованные payload + AAD = `file_id:position`).
- Ключи пользователей (user_key): RSA-2048-OAEP с серверным RSA-ключом.

### Потоковый фильтр частей (SF01)

Перед AES-256-GCM каждая часть дополнительно XOR-кодируется потоком: ключ —
`sha1(логин пользователя)` (логин = `User.username`, email), offset —
`position * chunk_size`. Первые 4 байта магии payload (`GCM1`) заменяются на
маркер `SF01`. При расшифровке маркер восстанавливается и payload разбирается
как обычный GCM1, после чего применяется XOR-раскодирование. Старые файлы
(`GCM1`/`CFB`) читаются без фильтра. Реализовано в `storage/manager.py`
(`_stream_xor_key`, `_encrypt_chunk`/`_decrypt_chunk`); первые 4 байта магии
`GCM1`/`SF01` используются для обнаружения режима. Ключ фильтра — обфускация,
не защита: он воспроизводится по известному логину. Аутентифицированная
защита — AES-256-GCM с AAD.

### `auth`
Логика регистрации и авторизации без привязки к HTTP:
- `register` — создать пользователя + отправить код подтверждения;
- `verify_email` — подтвердить код;
- `login` — вход с проверкой 2FA/токенов;
- `change_password` — смена (старый пароль верифицируется, ключ перешифровывается);
- `reset_password` — восстановление (новый случайный ключ + письмо);
- `delete_account` — удаление каскадом.

Требует реализации `KeyRingService` (Protocol в auth.py) — конкретика
предоставляется вызывающей стороной (web: `api/deps.py` `KeyRingService`).

### `storage/`
Абстракция `StorageDriver` (store/fetch/purge/is_connected) +
`StorageError`. `factory.build_driver(account)` — выбор драйвера по типу.
Драйверы: FTP, FTPS, SFTP, IMAP, WebDAV, S3, VK, SMB. `manager.py` —
логика репликации файлов (low/medium/high) и выбора аккаунтов.
`worker.py` — изолированный процесс для store/fetch/purge частей
(IPC по pipe). `driver_cache.py` — кэш драйверов.

### `keyring` / `keyring_server`
`UserKeyStore` — локальный хранитель ключей (crypto.wrap_user_key/unwrap_user_key).
Альтернатива — изолированный `KeyRingClient` (multiprocessing + pipe IPC):
держат ключи и RSA не проникая в главный процесс.

### `hooks`
`ExtensionRegistry` — глобальный словарь хуков. Дефолт: `http_open` →
прямой `urlopen`. Расширение подключает свой транспорт через `set_http_open()`.

### `tls` / `mtls`
`tls.ensure_certificate(data_dir, hosts, overwrite)` — самоподписанный
серверный сертификат (HTTPS). `mtls.MTLSStore` — CA и выпуск клиентских
сертификатов (mTLS) для nginx.

### `log` / `mailer`
Централизованное логирование (RotatingFileHandler) и отправка писем
(SMTP или лог-режим).

## Что управляет вызывающая сторона

- FastAPI/uvicorn и маршруты;
- сериализация ответов;
- фоновые задачи загрузки (ThreadPoolExecutor) и гейтвей загрузок;
- раздача static-ассетов (веб-интерфейс);
- TLS termination перед app-сервером (например, nginx).
