"""Versioned AES-256-GCM encryption for provider credentials. Key lives outside the database."""

from __future__ import annotations

import base64
import os
import secrets

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.hashes import SHA256
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

CURRENT_KEY_VERSION = 1


def _derive_aes_key(secret: str, version: int) -> bytes:
    hkdf = HKDF(
        algorithm=SHA256(),
        length=32,
        salt=f"serviceline-cred-v{version}".encode(),
        info=b"provider-credentials",
    )
    return hkdf.derive(secret.encode("utf-8"))


def encrypt_secret(plaintext: str, master_secret: str, version: int = CURRENT_KEY_VERSION) -> bytes:
    key = _derive_aes_key(master_secret, version)
    nonce = secrets.token_bytes(12)
    aes = AESGCM(key)
    ct = aes.encrypt(nonce, plaintext.encode("utf-8"), f"v{version}".encode())
    header = bytes([version])
    return header + nonce + ct


def decrypt_secret(blob: bytes, master_secret: str) -> str:
    if len(blob) < 14:
        raise ValueError("ciphertext too short")
    version = blob[0]
    nonce = blob[1:13]
    ct = blob[13:]
    key = _derive_aes_key(master_secret, version)
    aes = AESGCM(key)
    return aes.decrypt(nonce, ct, f"v{version}".encode()).decode("utf-8")


def rotate_blob(blob: bytes, master_secret: str, new_version: int = CURRENT_KEY_VERSION) -> bytes:
    plaintext = decrypt_secret(blob, master_secret)
    return encrypt_secret(plaintext, master_secret, new_version)


def generate_master_secret() -> str:
    return base64.urlsafe_b64encode(os.urandom(48)).decode("ascii")
