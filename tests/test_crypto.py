"""Тесты шифрования ядра core (pure Python, без внешних сервисов)."""

from __future__ import annotations

import pytest

from dsc_vfs_core import crypto


def test_derive_key_deterministic():
    """Одинаковые пароль+соль дают один ключ."""
    salt = b"0123456789abcdef"
    assert crypto.derive_key("password", salt) == crypto.derive_key("password", salt)


def test_derive_key_differs_by_password():
    salt = b"0123456789abcdef"
    assert crypto.derive_key("password", salt) != crypto.derive_key("other", salt)


def test_encrypt_decrypt_gcm_roundtrip():
    data = "secret data"
    payload = crypto.encrypt_gcm(data.encode("utf-8"), "password")
    assert crypto.decrypt_gcm(payload, "password") == data.encode("utf-8")


def test_encrypt_decrypt_aead_roundtrip():
    data = b"chunk of file"
    aad = b"file-id|chunk-1"
    payload = crypto.encrypt_aead(data, "password", aad)
    assert crypto.decrypt_aead(payload, "password", aad) == data


def test_aead_rejects_wrong_aad():
    data = b"chunk"
    payload = crypto.encrypt_aead(data, "password", b"file-1|chunk-1")
    with pytest.raises(ValueError):
        crypto.decrypt_aead(payload, "password", b"file-2|chunk-2")


def test_encrypt_part_is_aead():
    """Алиас encrypt_part ведёт себя как encrypt_aead (формат GCM1)."""
    payload = crypto.encrypt_part(b"data", "password", b"aad")
    assert crypto.is_aead_payload(payload)
    assert crypto.decrypt_part(payload, "password", b"aad") == b"data"


def test_cfb_payload_is_not_aead():
    """Устаревший CFB-формат не замаскирован под GCM1."""
    payload = crypto.encrypt_cfb(b"legacy", "password")
    assert not crypto.is_aead_payload(payload)


def test_wrong_password_rejected():
    payload = crypto.encrypt_gcm(b"data", "password")
    with pytest.raises(ValueError):
        crypto.decrypt_gcm(payload, "wrong")


def test_hash_verify_password():
    stored = crypto.hash_password("correct horse")
    assert crypto.verify_password("correct horse", stored) is True
    assert crypto.verify_password("wrong", stored) is False


def test_hash_password_unique_salts():
    """Два хеши одного пароля не совпадают (случайная соль)."""
    assert crypto.hash_password("p") != crypto.hash_password("p")


def test_wrap_unwrap_user_key_roundtrip():
    user_key = crypto.generate_user_key()
    assert len(user_key) == 64  # 32 bytes in hex
    wrapped = crypto.wrap_user_key(user_key, "password")
    assert crypto.unwrap_user_key(wrapped, "password") == user_key


def test_wrap_unwrap_user_key_wrong_password():
    user_key = crypto.generate_user_key()
    wrapped = crypto.wrap_user_key(user_key, "password")
    with pytest.raises(ValueError):
        crypto.unwrap_user_key(wrapped, "wrong")


def test_account_password_roundtrip():
    user_key = crypto.generate_user_key()
    cipher = crypto.encrypt_account_password("ftp-secret", user_key)
    assert crypto.decrypt_account_password(cipher, user_key) == "ftp-secret"


def test_account_password_wrong_key_rejected():
    cipher = crypto.encrypt_account_password("secret", "key-a")
    with pytest.raises(ValueError):
        crypto.decrypt_account_password(cipher, "key-b")


def test_node_password_roundtrip():
    master = crypto.generate_master_key()
    cipher = crypto.encrypt_node_password("node-secret", master)
    assert crypto.decrypt_node_password(cipher, master) == "node-secret"


def test_node_password_wrong_master_rejected():
    cipher = crypto.encrypt_node_password("node-secret", "master-a")
    with pytest.raises(ValueError):
        crypto.decrypt_node_password(cipher, "master-b")


def test_rsa_keypair_generates_both():
    private_pem, public_pem = crypto.generate_rsa_keypair()
    assert "BEGIN PRIVATE KEY" in private_pem or "RSA PRIVATE KEY" in private_pem
    assert "BEGIN PUBLIC KEY" in public_pem or "RSA PUBLIC KEY" in public_pem


def test_new_password_length_and_entropy():
    assert len(crypto.new_password(32)) == 32
    assert crypto.new_password() != crypto.new_password()
