# Архитектура dsc-vfs-core

Ядро — библиотека, из которой собираются любые интерфейсы (веб, GUI, CLI).
Оно не содержит HTTP/FastAPI и не знает о том, как вызывается.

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
- Части файлов: AES-256-GCM (зашифрованные payload + AAD = путь части).
- Ключи пользователей (user_key): RSA-2048-OAEP с серверным RSA-ключом.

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
