"""Pure stdlib password hashing (scrypt) and HS256 JWT signing/verification."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
import uuid
from typing import Any

from ai_lifecycle.auth.errors import InvalidAuthConfigError, InvalidCredentialsError
from ai_lifecycle.auth.schemas import TokenPayload
from ai_lifecycle.common.authorization import Role

_MIN_PASSWORD_LEN = 8
_MAX_PASSWORD_LEN = 256
_MIN_SECRET_LEN = 32
_SCRYPT_N = 2**14
_SCRYPT_R = 8
_SCRYPT_P = 1
_SCRYPT_DKLEN = 32


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(encoded: str) -> bytes:
    pad = "=" * (-len(encoded) % 4)
    return base64.urlsafe_b64decode(encoded + pad)


def validate_jwt_secret(secret: str | None) -> str:
    if not secret or len(secret.strip()) < _MIN_SECRET_LEN:
        raise InvalidAuthConfigError(
            f"AUTH_JWT_SECRET must be configured with at least {_MIN_SECRET_LEN} "
            "characters when AUTH_MODE=jwt"
        )
    return secret


def hash_password(password: str) -> str:
    """Hash a password with per-user random salt using scrypt."""
    if not isinstance(password, str) or len(password) < _MIN_PASSWORD_LEN:
        raise ValueError(f"Password must be at least {_MIN_PASSWORD_LEN} characters long")
    if len(password) > _MAX_PASSWORD_LEN:
        raise ValueError(f"Password must not exceed {_MAX_PASSWORD_LEN} characters")
    salt = secrets.token_bytes(16)
    dk = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=_SCRYPT_N,
        r=_SCRYPT_R,
        p=_SCRYPT_P,
        dklen=_SCRYPT_DKLEN,
    )
    return f"scrypt${salt.hex()}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a plaintext password against a stored scrypt hash in constant time."""
    if not isinstance(password, str) or not isinstance(stored_hash, str):
        return False
    parts = stored_hash.split("$")
    if len(parts) != 3 or parts[0] != "scrypt":
        return False
    try:
        salt = bytes.fromhex(parts[1])
        expected = bytes.fromhex(parts[2])
    except ValueError:
        return False
    derived = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=_SCRYPT_N,
        r=_SCRYPT_R,
        p=_SCRYPT_P,
        dklen=len(expected),
    )
    return hmac.compare_digest(derived, expected)


def create_access_token(
    *,
    user_id: uuid.UUID,
    username: str,
    roles: frozenset[Role] | tuple[Role, ...],
    secret: str,
    ttl_minutes: int = 480,
) -> str:
    """Create an HS256 signed JWT access token."""
    valid_secret = validate_jwt_secret(secret)
    if ttl_minutes <= 0:
        raise InvalidAuthConfigError("AUTH_TOKEN_TTL_MINUTES must be positive")
    now = int(time.time())
    header = {"alg": "HS256", "typ": "JWT"}
    payload: dict[str, Any] = {
        "sub": str(user_id),
        "username": username,
        "roles": sorted(r.value for r in roles),
        "iat": now,
        "exp": now + ttl_minutes * 60,
    }
    header_b64 = _b64url_encode(
        json.dumps(header, separators=(",", ":"), sort_keys=True).encode("utf-8")
    )
    payload_b64 = _b64url_encode(
        json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    )
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    sig = hmac.new(valid_secret.encode("utf-8"), signing_input, hashlib.sha256).digest()
    return f"{header_b64}.{payload_b64}.{_b64url_encode(sig)}"


def decode_access_token(token: str, *, secret: str) -> TokenPayload:
    """Verify an HS256 JWT and extract its validated TokenPayload."""
    valid_secret = validate_jwt_secret(secret)
    if not isinstance(token, str) or not token.strip():
        raise InvalidCredentialsError("Missing access token")
    parts = token.strip().split(".")
    if len(parts) != 3:
        raise InvalidCredentialsError("Malformed access token")
    header_b64, payload_b64, sig_b64 = parts

    try:
        header = json.loads(_b64url_decode(header_b64).decode("utf-8"))
        if not isinstance(header, dict) or header.get("alg") != "HS256":
            raise InvalidCredentialsError("Unsupported token algorithm")
    except InvalidCredentialsError:
        raise
    except Exception as exc:
        raise InvalidCredentialsError("Invalid token header") from exc

    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    expected_sig = hmac.new(valid_secret.encode("utf-8"), signing_input, hashlib.sha256).digest()
    try:
        provided_sig = _b64url_decode(sig_b64)
    except Exception as exc:
        raise InvalidCredentialsError("Invalid token signature encoding") from exc

    if not hmac.compare_digest(provided_sig, expected_sig):
        raise InvalidCredentialsError("Invalid access token signature")

    try:
        raw_payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
    except Exception as exc:
        raise InvalidCredentialsError("Invalid token payload") from exc

    if not isinstance(raw_payload, dict):
        raise InvalidCredentialsError("Token payload must be a JSON object")

    exp = raw_payload.get("exp")
    iat = raw_payload.get("iat")
    if isinstance(exp, bool) or not isinstance(exp, int) or exp <= int(time.time()):
        raise InvalidCredentialsError("Access token has expired")
    if isinstance(iat, bool) or not isinstance(iat, int):
        raise InvalidCredentialsError("Invalid token issued-at claim")

    try:
        user_id = uuid.UUID(str(raw_payload.get("sub", "")))
        username = str(raw_payload.get("username", "")).strip()
        raw_roles = raw_payload.get("roles")
        if not username or not isinstance(raw_roles, list) or not raw_roles:
            raise InvalidCredentialsError("Token missing subject or roles")
        roles = tuple(Role(str(r)) for r in raw_roles)
    except InvalidCredentialsError:
        raise
    except Exception as exc:
        raise InvalidCredentialsError("Malformed token claims") from exc

    return TokenPayload(
        user_id=user_id,
        username=username,
        roles=roles,
        iat=iat,
        exp=exp,
    )
