"""Тесты настроек AppSettings."""

from __future__ import annotations

import json

from dsc_vfs_core.settings import AppSettings


def test_defaults_prod_mode(tmp_settings):
    """По умолчанию prod-режим."""
    assert tmp_settings.is_dev is False
    assert tmp_settings.app_env == "prod"


def test_is_dev_when_dev_env(tmp_settings):
    tmp_settings.app_env = "dev"
    assert tmp_settings.is_dev is True


def test_database_url_contains_host_port_name(tmp_settings):
    tmp_settings.db_user = "u"
    tmp_settings.db_password = "p@ss"
    tmp_settings.db_host = "db.example.test"
    tmp_settings.db_port = 5433
    tmp_settings.db_name = "mydb"
    url = tmp_settings.database_url()
    assert "db.example.test" in url
    assert "5433" in url
    assert "mydb" in url
    assert "p%40ss" in url  # пароль со спецсимволом URL-экранирован


def test_save_and_load_roundtrip(tmp_settings, tmp_path):
    tmp_settings.db_host = "db-2.example.test"
    tmp_settings.rate_limit_max = 42
    out = tmp_settings.save()
    assert out.exists()
    loaded = AppSettings.load(out)
    assert loaded.db_host == "db-2.example.test"
    assert loaded.rate_limit_max == 42


def test_save_and_load_excludes_none(tmp_settings):
    out = tmp_settings.save()
    data = json.loads(out.read_text(encoding="utf-8"))
    for key, value in data.items():
        assert value is not None


def test_ensure_dirs_creates_data_dir(tmp_settings):
    assert not tmp_settings.data_dir.exists()
    tmp_settings.ensure_dirs()
    assert tmp_settings.data_dir.exists()


def test_ensure_rsa_keys_generates_and_saves(tmp_settings):
    tmp_settings.ensure_rsa_keys()
    assert tmp_settings.rsa_private_pem
    assert tmp_settings.rsa_public_pem
    # Второй вызов не перезаписывает существующие ключи.
    priv_before = tmp_settings.rsa_private_pem
    tmp_settings.ensure_rsa_keys()
    assert tmp_settings.rsa_private_pem == priv_before


def test_ensure_master_key_generates_and_saves(tmp_settings):
    key = tmp_settings.ensure_master_key()
    assert key
    assert tmp_settings.master_key == key
    # Второй вызов возвращает тот же ключ.
    assert tmp_settings.ensure_master_key() == key


def test_tls_san_hosts_defaults(tmp_settings):
    tmp_settings.api_host = "127.0.0.1"
    hosts = tmp_settings.tls_san_hosts()
    assert "127.0.0.1" in hosts


def test_tls_san_hosts_explicit(tmp_settings):
    tmp_settings.tls_hosts = ["vpn.example.test", "example.test"]
    assert tmp_settings.tls_san_hosts() == ["vpn.example.test", "example.test"]
