# Модули ядра

## Основное назначение

Файл делится на части; каждая часть шифруется своим ключом и размещается
на произвольном аккаунте; при скачивании части качаются параллельно и
собираются по порядку.

| Путь | Суть |
| --- | --- |
| `dsc_vfs_core.models` | ORM: Base + все таблицы |
| `dsc_vfs_core.db` | `Database` (движок, сессии) + `Repos` |
| `dsc_vfs_core.repos.*` | Репозитории по одному на таблицу |
| `dsc_vfs_core.settings` | `AppSettings`, `ensure_*`, `DEFAULT_TOKEN_TTL_SECONDS` |
| `dsc_vfs_core.crypto` | `hash/verify_password` (Argon2id), `wrap/unwrap_user_key`, `encrypt/decrypt_part` (AES-256-GCM), `generate_user_key`, `generate_rsa_keypair` |
| `dsc_vfs_core.auth` | `register`, `verify_email_code`, `login`, `change_password`, `reset_password`, `delete_account`; `AuthError` |
| `dsc_vfs_core.keyring` | `UserKeyStore`, `UserKeyError` — локальное хранение ключей |
| `dsc_vfs_core.keyring_server` | `KeyRingClient` (изолированный процесс IPC) |
| `dsc_vfs_core.hooks` | `ExtensionRegistry`, `hooks`, `http_open` |
| `dsc_vfs_core.log` | `setup_logging`, `get_logger` |
| `dsc_vfs_core.mailer` | `send_code` (SMTP или лог-режим) |
| `dsc_vfs_core.mtls` | `MTLSStore` (CA, выпуск клиентских сертификатов) |
| `dsc_vfs_core.tls` | `ensure_certificate`, `load_certificate_pem` |
| `dsc_vfs_core.storage.base` | `StorageDriver`, `StorageError`, `open_url`, `http_endpoint`, retry-хелперы |
| `dsc_vfs_core.storage.factory` | `build_driver`, `ALL_DRIVERS` |
| `dsc_vfs_core.storage.manager` | `StorageManager`, репликация, выбор аккаунтов, потоковый XOR-фильтр (SF01) |
| `dsc_vfs_core.storage.worker` | `ChunkWorkerClient` (IPC для store/fetch/purge) |
| `dsc_vfs_core.storage.driver_cache` | `DriverCache` — кэш драйверов |
| `dsc_vfs_core.storage.{ftp,ftps,sftp,imap,webdav,s3,vk,smb}` | Драйверы хранилищ |
