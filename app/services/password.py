from pwdlib import PasswordHash
from pwdlib.exceptions import (
    HashVerificationError,
    UnknownHashError,
)

ph = PasswordHash.recommended()


def hash_password(password: str) -> str:
    return ph.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    try:
        return ph.verify(password, hashed_password)
    except (HashVerificationError, UnknownHashError):
        return False