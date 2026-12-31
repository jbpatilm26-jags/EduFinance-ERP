from datetime import UTC, datetime
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import (
    HTTPAuthorizationCredentials,
    HTTPBearer,
)
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.database.session import get_db
from app.services.auth.models import (
    User,
    UserRole,
    UserSession,
)

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_session(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(bearer_scheme),
    ],
    db: Annotated[Session, Depends(get_db)],
) -> UserSession:

    unauthorized = HTTPException(
        status_code=401,
        detail="Invalid or expired authentication",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if credentials is None:
        raise unauthorized

    try:
        payload = decode_access_token(credentials.credentials)

        user_id = int(payload["sub"])
        session_id = payload["sid"]

    except (
        jwt.InvalidTokenError,
        ValueError,
        TypeError,
        KeyError,
    ):
        raise unauthorized

    if not isinstance(session_id, str):
        raise unauthorized

    session = db.get(UserSession, session_id)

    if (
        session is None
        or session.user_id != user_id
        or session.is_revoked
        or session.expires_at <= datetime.now(UTC)
    ):
        raise unauthorized

    if not session.user.is_active:
        raise unauthorized

    return session


def get_current_user(
    session: Annotated[
        UserSession,
        Depends(get_current_session),
    ],
) -> User:

    return session.user


def require_roles(*allowed_roles: UserRole):

    def role_checker(
        current_user: Annotated[
            User,
            Depends(get_current_user),
        ],
    ) -> User:

        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=403,
                detail="Insufficient permissions",
            )

        return current_user

    return role_checker
