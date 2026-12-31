import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.database.session import Base, get_db
from app.main import app
from app.services.auth.models import UserRole
from app.services.auth.schemas import UserRegister
from app.services.auth.service import create_user


@pytest.fixture
def client():

    test_url = settings.database_url.set(database="edufinance_test")

    assert test_url.database == "edufinance_test"

    engine = create_engine(test_url)

    TestingSession = sessionmaker(
        bind=engine,
        autoflush=False,
    )

    Base.metadata.create_all(engine)

    def override_get_db():

        with TestingSession() as db:
            yield db

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as test_client:
            yield test_client

    finally:
        app.dependency_overrides.pop(get_db, None)
        Base.metadata.drop_all(engine)
        engine.dispose()


@pytest.fixture
def student_data():

    return {
        "name": "Integration Student",
        "email": f"student-{uuid.uuid4().hex}@example.com",
        "password": "IntegrationTest@2026",
    }


def register_and_login(client, data):

    response = client.post(
        "/api/auth/register",
        json=data,
    )

    assert response.status_code == 201

    response = client.post(
        "/api/auth/login",
        json={
            "email": data["email"],
            "password": data["password"],
        },
    )

    assert response.status_code == 200

    return response.json()


def auth_headers(token):

    return {"Authorization": f"Bearer {token}"}


def test_student_registration(client, student_data):

    response = client.post(
        "/api/auth/register",
        json=student_data,
    )

    assert response.status_code == 201
    assert response.json()["role"] == "student"
    assert "password_hash" not in response.json()


def test_duplicate_registration(client, student_data):

    client.post(
        "/api/auth/register",
        json=student_data,
    )

    response = client.post(
        "/api/auth/register",
        json=student_data,
    )

    assert response.status_code == 409


def test_registration_role_escalation(
    client,
    student_data,
):

    student_data["role"] = "admin"

    response = client.post(
        "/api/auth/register",
        json=student_data,
    )

    assert response.status_code == 422


def test_weak_password(client, student_data):

    student_data["password"] = "123"

    response = client.post(
        "/api/auth/register",
        json=student_data,
    )

    assert response.status_code == 422


def test_successful_login(client, student_data):

    tokens = register_and_login(
        client,
        student_data,
    )

    assert "access_token" in tokens
    assert "refresh_token" in tokens


def test_invalid_login(client, student_data):

    client.post(
        "/api/auth/register",
        json=student_data,
    )

    response = client.post(
        "/api/auth/login",
        json={
            "email": student_data["email"],
            "password": "WrongPassword",
        },
    )

    assert response.status_code == 401


def test_current_user(client, student_data):

    tokens = register_and_login(
        client,
        student_data,
    )

    response = client.get(
        "/api/auth/me",
        headers=auth_headers(tokens["access_token"]),
    )

    assert response.status_code == 200
    assert response.json()["email"] == student_data["email"]


def test_missing_token(client):

    response = client.get("/api/auth/me")

    assert response.status_code == 401


def test_invalid_token(client):

    response = client.get(
        "/api/auth/me",
        headers=auth_headers("invalid-token"),
    )

    assert response.status_code == 401


def test_student_admin_access_denied(
    client,
    student_data,
):

    tokens = register_and_login(
        client,
        student_data,
    )

    response = client.get(
        "/api/auth/admin-check",
        headers=auth_headers(tokens["access_token"]),
    )

    assert response.status_code == 403


def test_student_staff_access_denied(
    client,
    student_data,
):

    tokens = register_and_login(
        client,
        student_data,
    )

    response = client.get(
        "/api/auth/accountant-check",
        headers=auth_headers(tokens["access_token"]),
    )

    assert response.status_code == 403


def test_refresh_token_rotation(
    client,
    student_data,
):

    tokens = register_and_login(
        client,
        student_data,
    )

    response = client.post(
        "/api/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )

    assert response.status_code == 200

    new_tokens = response.json()

    assert new_tokens["refresh_token"] != tokens["refresh_token"]

    response = client.post(
        "/api/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )

    assert response.status_code == 401


def test_logout_revokes_session(
    client,
    student_data,
):

    tokens = register_and_login(
        client,
        student_data,
    )

    headers = auth_headers(tokens["access_token"])

    response = client.post(
        "/api/auth/logout",
        headers=headers,
    )

    assert response.status_code == 200

    response = client.get(
        "/api/auth/me",
        headers=headers,
    )

    assert response.status_code == 401

    response = client.post(
        "/api/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )

    assert response.status_code == 401


def test_admin_permissions(client):

    data = UserRegister(
        name="Integration Admin",
        email="admin-test@example.com",
        password="IntegrationAdmin@2026",
    )

    db_generator = app.dependency_overrides[get_db]()

    db = next(db_generator)

    try:
        create_user(db, data, UserRole.ADMIN)
    finally:
        db_generator.close()

    response = client.post(
        "/api/auth/login",
        json={
            "email": str(data.email),
            "password": data.password,
        },
    )

    assert response.status_code == 200

    headers = auth_headers(response.json()["access_token"])

    response = client.get(
        "/api/auth/admin-check",
        headers=headers,
    )

    assert response.status_code == 200

    response = client.post(
        "/api/auth/users",
        headers=headers,
        json={
            "name": "Integration Accountant",
            "email": "accountant-test@example.com",
            "password": "IntegrationAccountant@2026",
            "role": "accountant",
        },
    )

    assert response.status_code == 201
    assert response.json()["role"] == "accountant"

    response = client.get(
        "/api/auth/users",
        headers=headers,
    )

    assert response.status_code == 200
    assert len(response.json()) == 2
