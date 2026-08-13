"""Auth dependencies (Presentation layer).

get_current_user is the lock on every protected endpoint: it reads the
``Authorization: Bearer <token>`` header, verifies the JWT, loads the user
from Postgres, and 401s on any failure. Endpoints declare:

    def my_endpoint(current_user: User = Depends(get_current_user)):
"""
from typing import Optional

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from application.services.auth import decode_token
from db.repositories import UserRepository
from db.session import get_db
from domain.models import User

# auto_error=False: a missing header becomes OUR 401 with a controlled
# message (FastAPI's default would be a 403 with a different shape).
_bearer = HTTPBearer(auto_error=False)

_UNAUTHORIZED = status.HTTP_401_UNAUTHORIZED


def _unauthorized(detail: str) -> HTTPException:
    # WWW-Authenticate tells the client the expected scheme (RFC 6750).
    return HTTPException(_UNAUTHORIZED, detail, headers={"WWW-Authenticate": "Bearer"})


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer),
    db: Session = Depends(get_db),
) -> User:
    """Resolve the Bearer token to a User, or raise 401."""
    if credentials is None:
        raise _unauthorized("Not authenticated")

    try:
        user_id = decode_token(credentials.credentials)
    except (jwt.InvalidTokenError, ValueError):
        # Expired, tampered, or malformed token — same message for all.
        raise _unauthorized("Invalid or expired token")

    user = UserRepository(db).get(user_id)
    if user is None:
        # Token was valid but the user no longer exists.
        raise _unauthorized("Invalid or expired token")

    return user
