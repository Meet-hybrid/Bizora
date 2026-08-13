"""Password hashing and JWT token creation/decoding (Application layer).

Pure logic — no HTTP, no SQLAlchemy. The presentation layer (security.py)
turns decode failures into 401s; endpoints use hash/verify for signup/login.

Why Argon2id: winner of the Password Hashing Competition and the current
FastAPI recommendation (passlib is abandoned and breaks on modern Python).
pwdlib's ``recommended()`` picks safe defaults (Argon2id, tuned params).

Why PyJWT: actively maintained; python-jose is unmaintained with a known
algorithm-confusion CVE.
"""
import os
from datetime import datetime, timedelta, timezone
from uuid import UUID

import jwt
from pwdlib import PasswordHash

# One instance, shared process-wide (Argon2 parameter tuning is expensive).
password_hash = PasswordHash.recommended()

# Precomputed once at import: login verifies against this when the email is
# unknown, so the unknown-email path takes the SAME Argon2 time as a real
# password check — otherwise response timing leaks which emails exist.
DUMMY_HASH = password_hash.hash("bizora-dummy-password")

TOKEN_EXPIRE_MINUTES = int(os.getenv("TOKEN_EXPIRE_MINUTES", "60"))


def _secret_key() -> str:
    """Read at call time so tests can inject their own key via env."""
    key = os.getenv("SECRET_KEY")
    if not key:
        raise RuntimeError(
            "SECRET_KEY is not set. Copy .env.example to .env and set SECRET_KEY."
        )
    return key


def hash_password(plain: str) -> str:
    """Hash a plaintext password with Argon2id (never store the plaintext)."""
    return password_hash.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    """Constant-time comparison of a password against a stored hash."""
    return password_hash.verify(plain, hashed)


def create_access_token(user_id: UUID) -> str:
    """Issue a signed HS256 JWT with standard claims:
    sub (subject = user id), iat (issued-at), exp (expiry)."""
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(minutes=TOKEN_EXPIRE_MINUTES),
    }
    return jwt.encode(payload, _secret_key(), algorithm="HS256")


def decode_token(token: str) -> UUID:
    """Verify a token's signature + expiry and return the user id.

    Raises jwt.InvalidTokenError (expired, bad signature, malformed) or
    ValueError (non-UUID subject) — callers turn those into 401s.
    """
    payload = jwt.decode(token, _secret_key(), algorithms=["HS256"])
    # .get with default: a missing/empty sub raises ValueError below
    # (caught as 401 by the dependency) instead of KeyError (a 500).
    return UUID(payload.get("sub", ""))
