from datetime import datetime, timedelta, timezone

import jwt
import pytest

from app.core.config import settings

from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token,
    generate_refresh_token,
    hash_refresh_token
)


def test_password_hashing():

    password = "TestPassword@123"

    hashed = hash_password(password)

    assert hashed != password
    assert hashed.startswith("$argon2id$")


def test_correct_password():

    hashed = hash_password("TestPassword@123")

    assert verify_password(
        "TestPassword@123",
        hashed
    )


def test_incorrect_password():

    hashed = hash_password("TestPassword@123")

    assert not verify_password(
        "WrongPassword",
        hashed
    )


def test_unique_password_hashes():

    first = hash_password("TestPassword@123")

    second = hash_password("TestPassword@123")

    assert first != second


def test_access_token():

    token = create_access_token(
        user_id=1,
        session_id="test-session"
    )

    payload = decode_access_token(token)

    assert payload["sub"] == "1"
    assert payload["sid"] == "test-session"
    assert payload["type"] == "access"


def test_invalid_access_token():

    with pytest.raises(jwt.InvalidTokenError):

        decode_access_token("invalid-token")


def test_expired_access_token():

    now = datetime.now(timezone.utc)

    payload = {
        "sub": "1",
        "sid": "test-session",
        "type": "access",
        "iat": now - timedelta(minutes=10),
        "exp": now - timedelta(minutes=1),
        "jti": "expired-test"
    }

    token = jwt.encode(
        payload,
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM
    )

    with pytest.raises(jwt.ExpiredSignatureError):

        decode_access_token(token)


def test_refresh_token_generation():

    first = generate_refresh_token()
    second = generate_refresh_token()

    assert first != second
    assert len(first) >= 48


def test_refresh_token_hash():

    token = generate_refresh_token()

    hashed = hash_refresh_token(token)

    assert hashed != token
    assert len(hashed) == 64
    assert hashed == hash_refresh_token(token)