"""Фэйк-тесты слоя хранения (фабрика драйверов и кэш соединений).

Фабрика `build_driver` и `DriverCache` тестируются с подставным
(фейковым) драйвером, не выполняющим сетевых операций.
"""

from __future__ import annotations

import pytest

from dsc_vfs_core.models import Account
from dsc_vfs_core.storage.base import StorageDriver
from dsc_vfs_core.storage.driver_cache import DriverCache
from dsc_vfs_core.storage.factory import ALL_DRIVERS, build_driver


def _make_account(driver: str, account_id: int = 1) -> Account:
    return Account(
        user_id=1,
        driver=driver,
        label=f"t-{driver}",
        host="host",
        port=0,
        login="login",
        password_cipher="",
        path="_vfs",
        enabled=True,
        id=account_id,
    )


# ---------------------------------------------------------------------------
# build_driver (фабрика)
# ---------------------------------------------------------------------------

EXPECTED_DRIVERS = {"ftp", "ftps", "sftp", "webdav", "s3", "vk", "smb", "imap"}


def test_factory_registry_covers_all_drivers():
    """Реестр фабрики содержит все поддерживаемые типы хранилищ."""
    assert EXPECTED_DRIVERS <= set(ALL_DRIVERS)


@pytest.mark.parametrize(
    "driver,expected",
    [
        ("ftp", "FTPDriver"),
        ("ftps", "FTPSDriver"),
        ("sftp", "SFTPDriver"),
        ("webdav", "WebDAVDriver"),
        ("s3", "S3Driver"),
        ("vk", "VKDriver"),
        ("smb", "SMBDriver"),
        ("imap", "IMAPDriver"),
    ],
)
def test_factory_builds_right_class(driver, expected):
    """build_driver возвращает класс, соответствующий типу аккаунта."""
    drv = build_driver(
        account=_make_account(driver),
        password="p",
        chunk_size=1 << 20,
        op_retries=0,
        retry_delay=0,
    )
    assert type(drv).__name__ == expected


def test_factory_unknown_driver_falls_back_to_imap():
    """Неизвестный тип аккаунта откатывается на IMAPDriver."""
    drv = build_driver(
        account=_make_account("unknown-xyz"),
        password="p",
        chunk_size=1 << 20,
        op_retries=0,
    )
    assert type(drv).__name__ == "IMAPDriver"


# ---------------------------------------------------------------------------
# DriverCache
# ---------------------------------------------------------------------------


class _FakeDriver(StorageDriver):
    """Мини-драйвер без сетевых операций, с счётчиком finish()."""

    created = 0

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.finished = 0
        _FakeDriver.created += 1

    def _connect(self) -> None:
        return None

    def _do_store(self, message: bytes) -> str:
        return "rid"

    def _do_fetch(self, remote_id: str) -> bytes:
        return b""

    def _do_purge(self, remote_id: str) -> bool:
        return True

    def finish(self) -> None:
        self.finished += 1


def _fake_factory(account):
    return lambda acc: _FakeDriver(
        account=acc, password="p", chunk_size=1024,
        max_attempts=1, op_retries=0, retry_delay=0,
    )(account)


def _factory_call_for(account):
    driver = _FakeDriver(
        account=account, password="p", chunk_size=1024,
        max_attempts=1, op_retries=0, retry_delay=0,
    )
    return driver.prepare()


def test_driver_cache_reuses_same_instance():
    cache = DriverCache(_factory_call_for, ttl=300)
    account = _make_account("ftp", account_id=7)
    d1, _ = cache.get(account)
    d2, _ = cache.get(account)
    assert d1 is d2


def test_driver_cache_creates_separate_for_accounts():
    cache = DriverCache(_factory_call_for, ttl=300)
    a = _make_account("ftp", account_id=7)
    b = _make_account("ftp", account_id=8)
    d1, _ = cache.get(a)
    d2, _ = cache.get(b)
    assert d1 is not d2


def test_driver_cache_evicts_after_ttl():
    _FakeDriver.created = 0
    cache = DriverCache(_factory_call_for, ttl=0)  # немедленный TTL
    account = _make_account("ftp", account_id=7)
    d1, _ = cache.get(account)
    assert _FakeDriver.created == 1
    d2, _ = cache.get(account)
    assert d1 is not d2
    assert d1.finished >= 1
    assert _FakeDriver.created == 2


def test_driver_cache_close_finishes_all():
    cache = DriverCache(_factory_call_for, ttl=300)
    cache.get(_make_account("ftp", account_id=1))
    cache.get(_make_account("ftp", account_id=2))
    drivers = list(cache._drivers.values())
    assert all(d[0].finished == 0 for d in drivers)
    cache.close()
    assert all(d[0].finished == 1 for d in drivers)
    assert cache._drivers == {}
    assert cache._locks == {}


def test_driver_cache_drop_removes_entry():
    cache = DriverCache(_factory_call_for, ttl=300)
    account = _make_account("ftp", account_id=7)
    d1, _ = cache.get(account)
    cache.drop(7)
    assert account.id not in cache._drivers
    assert d1.finished == 1
    d2, _ = cache.get(account)
    assert d1 is not d2
