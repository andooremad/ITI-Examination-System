"""Password hashing, validation, generation, and verification helpers using bcrypt."""

from __future__ import annotations

import re
import secrets
import string

import bcrypt

_BCRYPT_RE = re.compile(r"^\$2[aby]\$\d{2}\$[./A-Za-z0-9]{53}$")
_PASSWORD_ALPHABET = string.ascii_letters + string.digits + "!@#$%"


def hash_password(plain_password: str) -> str:
    """Hash a plain-text password and return a UTF-8 bcrypt hash string."""
    if not plain_password:
        raise ValueError("Password cannot be empty.")
    hashed = bcrypt.hashpw(plain_password.encode("utf-8"), bcrypt.gensalt())
    return hashed.decode("utf-8")


def is_placeholder_password(stored_hash: str | None) -> bool:
    """Return True if the stored hash is empty or a sample/placeholder value."""
    if not stored_hash:
        return True
    return "CHANGE_ME" in stored_hash.upper()


def is_valid_bcrypt_hash(stored_hash: str | None) -> bool:
    """Return True only if stored_hash is a structurally valid bcrypt hash."""
    if not stored_hash or is_placeholder_password(stored_hash):
        return False
    return bool(_BCRYPT_RE.match(stored_hash.strip()))


def generate_random_password(length: int = 12) -> str:
    """Generate a cryptographically strong random initial/reset password."""
    length = max(length, 10)
    while True:
        pwd = "".join(secrets.choice(_PASSWORD_ALPHABET) for _ in range(length))
        if (
            any(c.islower() for c in pwd)
            and any(c.isupper() for c in pwd)
            and any(c.isdigit() for c in pwd)
        ):
            return pwd


def verify_password(plain_password: str, stored_hash: str | None) -> bool:
    """Verify a plain-text password against a stored bcrypt hash.

    Returns False for empty, malformed, or placeholder ('CHANGE_ME') hashes.
    """
    if not plain_password or not is_valid_bcrypt_hash(stored_hash):
        return False
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"),
            stored_hash.strip().encode("utf-8"),
        )
    except (ValueError, TypeError):
        return False
