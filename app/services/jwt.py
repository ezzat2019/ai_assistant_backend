
import os

import jwt
from dotenv import load_dotenv
from datetime import datetime, timedelta, timezone

from app.core.config import ACCESS_TOKEN_EXPIRE_MINUTES

load_dotenv()

jwt_secret_key = os.getenv("JWT_SECRET_KEY")
ALGORITHM = "HS256"

if not jwt_secret_key:
    raise RuntimeError("JWT_SECRET_KEY is not set.")


def create_access_token(data: dict) -> str:
    """Issue a short-lived access JWT (never use for refresh)."""
    expiration = datetime.now(timezone.utc) + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )
    payload = {
        **data,
        "exp": expiration,
        "type": "access",
    }
    return jwt.encode(payload, jwt_secret_key, algorithm=ALGORITHM)


def decode_jwt_token(token: str) -> dict:
    try:
        return jwt.decode(
            token,
            jwt_secret_key,
            algorithms=[ALGORITHM],
        )
    except jwt.ExpiredSignatureError:
        raise ValueError("Token has expired")
    except jwt.InvalidTokenError:
        raise ValueError("Invalid token")


# Backward-compatible alias used by older call sites during transition
def create_jwt_token(data: dict, token_type: str = "access") -> str:
    if token_type != "access":
        raise ValueError("Only access JWTs are supported; use opaque refresh tokens")
    return create_access_token(data)
