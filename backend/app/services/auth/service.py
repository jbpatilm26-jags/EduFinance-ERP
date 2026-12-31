from datetime import UTC, datetime, timedelta

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import (
    create_access_token,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    verify_password,
)
from app.services.auth.models import User, UserRole, UserSession
from app.services.auth.schemas import (
    TokenResponse,
    UserRegister,
)


def create_user(
    db: Session,
    data: UserRegister,
    role: UserRole = UserRole.STUDENT,
) -> User:

    email = str(data.email).strip().lower()

    existing_user = db.scalar(select(User).where(User.email == email))

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="Email already registered",
        )

    user = User(
        name=data.name,
        email=email,
        password_hash=hash_password(data.password),
        role=role,
        is_active=True,
    )

    db.add(user)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Unable to create account",
        )

    db.refresh(user)

    return user


def authenticate_user(
    db: Session,
    email: str,
    password: str,
) -> User:

    user = db.scalar(select(User).where(User.email == email.strip().lower()))

    if (
        user is None
        or not verify_password(password, user.password_hash)
        or not user.is_active
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password",
        )

    return user


def create_session(
    db: Session,
    user: User,
) -> TokenResponse:

    refresh_token = generate_refresh_token()

    session = UserSession(
        user_id=user.id,
        refresh_token_hash=hash_refresh_token(refresh_token),
        expires_at=datetime.now(UTC)
        + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        is_revoked=False,
    )

    db.add(session)
    db.commit()
    db.refresh(session)

    return TokenResponse(
        access_token=create_access_token(
            user.id,
            session.id,
        ),
        refresh_token=refresh_token,
        expires_in=(settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60),
    )


def refresh_session(
    db: Session,
    refresh_token: str,
) -> TokenResponse:

    token_hash = hash_refresh_token(refresh_token)

    session = db.scalar(
        select(UserSession)
        .where(UserSession.refresh_token_hash == token_hash)
        .with_for_update()
    )

    if session is None or session.is_revoked or session.expires_at <= datetime.now(UTC):
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired refresh token",
        )

    user = db.get(User, session.user_id)

    if user is None or not user.is_active:
        raise HTTPException(
            status_code=401,
            detail="Account unavailable",
        )

    new_refresh_token = generate_refresh_token()

    session.refresh_token_hash = hash_refresh_token(new_refresh_token)

    db.commit()

    return TokenResponse(
        access_token=create_access_token(
            user.id,
            session.id,
        ),
        refresh_token=new_refresh_token,
        expires_in=(settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60),
    )


def revoke_session(
    db: Session,
    session: UserSession,
) -> None:

    session.is_revoked = True
    db.commit()


def list_users(db: Session) -> list[User]:

    return list(db.scalars(select(User).order_by(User.id)).all())
