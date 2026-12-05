import warnings
from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash

from app.core.config import settings


password_hash = PasswordHash.recommended()

JWT_SECRET_KEY = settings.jwt_secret_key

if not JWT_SECRET_KEY:
    raise RuntimeError(
        "JWT_SECRET_KEY is not configured. Add it to backend/.env "
        "(see .env.example)."
    )

JWT_ALGORITHM = settings.jwt_algorithm
ACCESS_TOKEN_EXPIRE_MINUTES = settings.access_token_expire_minutes

if len(JWT_SECRET_KEY) < 32:
    warnings.warn(
        "JWT_SECRET_KEY is shorter than 32 characters; use a long random value "
        "(e.g. `python -c \"import secrets; print(secrets.token_urlsafe(48))\"`).",
        stacklevel=2,
    )

# Verified when the account does not exist, so that "unknown user" and
# "wrong password" take about the same time (prevents account enumeration).
_DUMMY_PASSWORD_HASH = password_hash.hash("bookly-dummy-password")


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    return password_hash.verify(password, hashed_password)


def verify_dummy_password(password: str) -> None:
    password_hash.verify(password, _DUMMY_PASSWORD_HASH)


def create_access_token(user_id: str, role: str) -> str:
    now = datetime.now(timezone.utc)

    payload = {
        "sub": user_id,
        "role": role,
        "iat": now,
        "exp": now + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
    }

    return jwt.encode(
        payload,
        JWT_SECRET_KEY,
        algorithm=JWT_ALGORITHM,
    )


def decode_access_token(token: str) -> dict:
    return jwt.decode(
        token,
        JWT_SECRET_KEY,
        algorithms=[JWT_ALGORITHM],
    )
