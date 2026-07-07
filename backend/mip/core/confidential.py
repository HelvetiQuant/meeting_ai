"""Confidential meeting encryption (envelope encryption).

A confidential meeting has a random Data Encryption Key (DEK) used to encrypt
transcript text and AI insights. The DEK is wrapped twice:

  - with a Key Encryption Key (KEK) derived from the user's 5-word passphrase
    (PBKDF2) → required to VIEW the meeting.
  - with the server master KEK (from settings) → lets background workers encrypt
    content at processing time without holding the passphrase.

This gives encryption-at-rest plus passphrase-gated viewing.
"""
from __future__ import annotations

import base64
import os
import re
import unicodedata

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from passlib.context import CryptContext

from mip.core.config import settings

_pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")

PBKDF2_ITERATIONS = 200_000
REQUIRED_WORDS = 5

# Marker prefix so we can distinguish encrypted text from plaintext at read time.
ENC_PREFIX = "enc::"


class PassphraseError(ValueError):
    """Raised when a passphrase is malformed or incorrect."""


# ── Passphrase normalization & validation ───────────────────────────────────

def normalize_passphrase(raw: str) -> str:
    """Normalize a 5-word passphrase (voice or text) to a canonical form.

    Lowercases, strips accents and punctuation, collapses whitespace. Requires
    exactly 5 words.
    """
    if not raw:
        raise PassphraseError("Passphrase is empty")
    # Strip accents
    text = unicodedata.normalize("NFKD", raw)
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = text.lower()
    # Replace any non-alphanumeric with space
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    words = [w for w in text.split() if w]
    if len(words) != REQUIRED_WORDS:
        raise PassphraseError(
            f"Passphrase must be exactly {REQUIRED_WORDS} words (got {len(words)})"
        )
    return " ".join(words)


def hash_passphrase(normalized: str) -> str:
    return _pwd.hash(normalized)


def verify_passphrase(normalized: str, hashed: str) -> bool:
    try:
        return _pwd.verify(normalized, hashed)
    except Exception:
        return False


# ── Key derivation ───────────────────────────────────────────────────────────

def generate_salt() -> str:
    return base64.urlsafe_b64encode(os.urandom(16)).decode()


def _derive_fernet_key(secret: str, salt: str) -> bytes:
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=base64.urlsafe_b64decode(salt.encode()),
        iterations=PBKDF2_ITERATIONS,
    )
    key = kdf.derive(secret.encode())
    return base64.urlsafe_b64encode(key)


def _kek_from_passphrase(normalized: str, salt: str) -> Fernet:
    return Fernet(_derive_fernet_key(normalized, salt))


def _master_secret() -> str:
    return settings.CONFIDENTIAL_MASTER_KEY or settings.APP_SECRET_KEY


def _kek_master(salt: str) -> Fernet:
    return Fernet(_derive_fernet_key(_master_secret(), salt))


# ── DEK lifecycle ─────────────────────────────────────────────────────────────

def generate_dek() -> bytes:
    """A fresh Fernet key acts as the Data Encryption Key."""
    return Fernet.generate_key()


def wrap_dek(dek: bytes, kek: Fernet) -> str:
    return kek.encrypt(dek).decode()


def unwrap_dek(wrapped: str, kek: Fernet) -> bytes:
    return kek.decrypt(wrapped.encode())


def create_confidential_keys(passphrase_normalized: str) -> dict[str, str]:
    """Set up keys for a new confidential meeting.

    Returns dict with: passphrase_hash, enc_salt, wrapped_dek_user, wrapped_dek_master.
    """
    salt = generate_salt()
    dek = generate_dek()
    user_kek = _kek_from_passphrase(passphrase_normalized, salt)
    master_kek = _kek_master(salt)
    return {
        "passphrase_hash": hash_passphrase(passphrase_normalized),
        "enc_salt": salt,
        "wrapped_dek_user": wrap_dek(dek, user_kek),
        "wrapped_dek_master": wrap_dek(dek, master_kek),
    }


def dek_from_passphrase(passphrase_normalized: str, salt: str, wrapped_dek_user: str) -> bytes:
    """Recover the DEK using the user's passphrase (for viewing)."""
    try:
        kek = _kek_from_passphrase(passphrase_normalized, salt)
        return unwrap_dek(wrapped_dek_user, kek)
    except InvalidToken as exc:
        raise PassphraseError("Incorrect passphrase") from exc


def dek_from_master(salt: str, wrapped_dek_master: str) -> bytes:
    """Recover the DEK using the server master key (for workers encrypting content)."""
    kek = _kek_master(salt)
    return unwrap_dek(wrapped_dek_master, kek)


# ── Content encryption ────────────────────────────────────────────────────────

def encrypt_text(plaintext: str, dek: bytes) -> str:
    token = Fernet(dek).encrypt(plaintext.encode()).decode()
    return ENC_PREFIX + token


def decrypt_text(value: str, dek: bytes) -> str:
    if not value or not value.startswith(ENC_PREFIX):
        return value  # not encrypted
    token = value[len(ENC_PREFIX):]
    return Fernet(dek).decrypt(token.encode()).decode()


def is_encrypted(value: str) -> bool:
    return bool(value) and value.startswith(ENC_PREFIX)
