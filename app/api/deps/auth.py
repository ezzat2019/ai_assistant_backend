
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi_babel import _

from app.services.jwt import decode_jwt_token

security = HTTPBearer()


def verify_authorization(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> dict:
    try:
        token = credentials.credentials

        payload = decode_jwt_token(token)

        if payload.get("type") != "access":
            raise ValueError("Invalid token type")

        return {
            "email": payload["email"],
            "name": payload["name"],
        }

    except (ValueError, KeyError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=_("Invalid or expired token"),
            headers={"WWW-Authenticate": "Bearer"},
        )