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

CATEGORIES_URL = "/api/fees/categories"


# ==========================================================
# TEST DATABASE FIXTURE
# ==========================================================


@pytest.fixture()
def client():

    test_url = settings.database_url.set(database="edufinance_test")

    if test_url.database != "edufinance_test":
        raise RuntimeError("Unsafe test database configuration")

    engine = create_engine(test_url)

    TestingSessionLocal = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
    )

    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()

        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as test_client:
            yield test_client

    finally:
        app.dependency_overrides.pop(get_db, None)

        Base.metadata.drop_all(bind=engine)

        engine.dispose()


# ==========================================================
# AUTHENTICATION HELPER
# ==========================================================


def get_auth_headers(client, role):

    email = f"{role.value}@fee-tests.example.com"
    password = "FeeTestPassword@2026"

    db_generator = app.dependency_overrides[get_db]()
    db = next(db_generator)

    try:
        create_user(
            db,
            UserRegister(
                name=f"Test {role.value}",
                email=email,
                password=password,
            ),
            role,
        )

    finally:
        db_generator.close()

    response = client.post(
        "/api/auth/login",
        json={
            "email": email,
            "password": password,
        },
    )

    assert response.status_code == 200

    token = response.json()["access_token"]

    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def admin_headers(client):
    return get_auth_headers(
        client,
        UserRole.ADMIN,
    )


# ==========================================================
# CATEGORY HELPER
# ==========================================================


def create_test_category(
    client,
    headers,
    name="Tuition Fee",
):

    response = client.post(
        CATEGORIES_URL,
        headers=headers,
        json={
            "name": name,
            "description": "Test fee category",
        },
    )

    assert response.status_code == 201

    return response.json()


# ==========================================================
# TEST 1: CREATE CATEGORY
# ==========================================================


def test_create_category(client, admin_headers):

    category = create_test_category(
        client,
        admin_headers,
    )

    assert category["name"] == "Tuition Fee"
    assert category["is_active"] is True


# ==========================================================
# TEST 2: EXACT DUPLICATE
# ==========================================================


def test_duplicate_category(client, admin_headers):

    create_test_category(client, admin_headers)

    response = client.post(
        CATEGORIES_URL,
        headers=admin_headers,
        json={"name": "Tuition Fee"},
    )

    assert response.status_code == 409


# ==========================================================
# TEST 3: CASE-INSENSITIVE DUPLICATE
# ==========================================================


def test_case_insensitive_duplicate(
    client,
    admin_headers,
):

    create_test_category(client, admin_headers)

    response = client.post(
        CATEGORIES_URL,
        headers=admin_headers,
        json={"name": "TUITION FEE"},
    )

    assert response.status_code == 409


# ==========================================================
# TEST 4: NAME NORMALIZATION
# ==========================================================


def test_category_name_normalization(
    client,
    admin_headers,
):

    category = create_test_category(
        client,
        admin_headers,
        name="  Tuition   Fee  ",
    )

    assert category["name"] == "Tuition Fee"


# ==========================================================
# TEST 5: INVALID CATEGORY NAME
# ==========================================================


@pytest.mark.parametrize(
    "name",
    ["", "A", "   "],
)
def test_invalid_category_name(
    client,
    admin_headers,
    name,
):

    response = client.post(
        CATEGORIES_URL,
        headers=admin_headers,
        json={"name": name},
    )

    assert response.status_code == 422


# ==========================================================
# TEST 6: LIST CATEGORIES
# ==========================================================


def test_list_categories(client, admin_headers):

    create_test_category(
        client,
        admin_headers,
        "Tuition Fee",
    )

    create_test_category(
        client,
        admin_headers,
        "Library Fee",
    )

    response = client.get(
        CATEGORIES_URL,
        headers=admin_headers,
    )

    assert response.status_code == 200
    assert len(response.json()) == 2


# ==========================================================
# TEST 7: GET CATEGORY
# ==========================================================


def test_get_category(client, admin_headers):

    category = create_test_category(
        client,
        admin_headers,
    )

    response = client.get(
        f"{CATEGORIES_URL}/{category['id']}",
        headers=admin_headers,
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Tuition Fee"


# ==========================================================
# TEST 8: CATEGORY NOT FOUND
# ==========================================================


def test_category_not_found(
    client,
    admin_headers,
):

    response = client.get(
        f"{CATEGORIES_URL}/999999",
        headers=admin_headers,
    )

    assert response.status_code == 404


# ==========================================================
# TEST 9: UPDATE CATEGORY
# ==========================================================


def test_update_category(client, admin_headers):

    category = create_test_category(
        client,
        admin_headers,
    )

    response = client.patch(
        f"{CATEGORIES_URL}/{category['id']}",
        headers=admin_headers,
        json={"description": "Updated description"},
    )

    assert response.status_code == 200

    assert response.json()["description"] == "Updated description"


# ==========================================================
# TEST 10: DUPLICATE NAME DURING UPDATE
# ==========================================================


def test_duplicate_category_update(
    client,
    admin_headers,
):

    create_test_category(
        client,
        admin_headers,
        "Tuition Fee",
    )

    category = create_test_category(
        client,
        admin_headers,
        "Library Fee",
    )

    response = client.patch(
        f"{CATEGORIES_URL}/{category['id']}",
        headers=admin_headers,
        json={"name": "TUITION FEE"},
    )

    assert response.status_code == 409


# ==========================================================
# TEST 11: DEACTIVATE AND FILTER
# ==========================================================


def test_deactivate_category(
    client,
    admin_headers,
):

    category = create_test_category(
        client,
        admin_headers,
    )

    response = client.patch(
        f"{CATEGORIES_URL}/{category['id']}",
        headers=admin_headers,
        json={"is_active": False},
    )

    assert response.status_code == 200
    assert response.json()["is_active"] is False

    response = client.get(
        CATEGORIES_URL,
        headers=admin_headers,
        params={"active_only": True},
    )

    assert response.status_code == 200
    assert response.json() == []

    response = client.get(
        CATEGORIES_URL,
        headers=admin_headers,
    )

    assert len(response.json()) == 1


# ==========================================================
# TEST 12: SEARCH CATEGORY
# ==========================================================


def test_search_category(client, admin_headers):

    create_test_category(
        client,
        admin_headers,
        "Tuition Fee",
    )

    create_test_category(
        client,
        admin_headers,
        "Library Fee",
    )

    response = client.get(
        CATEGORIES_URL,
        headers=admin_headers,
        params={"search": "TUITION"},
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["name"] == "Tuition Fee"


# ==========================================================
# TEST 13: INVALID UPDATE
# ==========================================================


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"name": None},
        {"is_active": None},
    ],
)
def test_invalid_category_update(
    client,
    admin_headers,
    payload,
):

    category = create_test_category(
        client,
        admin_headers,
    )

    response = client.patch(
        f"{CATEGORIES_URL}/{category['id']}",
        headers=admin_headers,
        json=payload,
    )

    assert response.status_code == 422


# ==========================================================
# TEST 14: ACCOUNTANT ACCESS
# ==========================================================


def test_accountant_can_create_category(client):

    headers = get_auth_headers(
        client,
        UserRole.ACCOUNTANT,
    )

    response = client.post(
        CATEGORIES_URL,
        headers=headers,
        json={"name": "Tuition Fee"},
    )

    assert response.status_code == 201


# ==========================================================
# TEST 15: STUDENT AND PARENT ACCESS DENIED
# ==========================================================


@pytest.mark.parametrize(
    "role",
    [UserRole.STUDENT, UserRole.PARENT],
)
def test_unauthorized_role(client, role):

    headers = get_auth_headers(
        client,
        role,
    )

    response = client.post(
        CATEGORIES_URL,
        headers=headers,
        json={"name": "Tuition Fee"},
    )

    assert response.status_code == 403

    response = client.get(
        CATEGORIES_URL,
        headers=headers,
    )

    assert response.status_code == 403


# ==========================================================
# TEST 16: MISSING AUTHENTICATION
# ==========================================================


def test_missing_authentication(client):

    response = client.get(
        CATEGORIES_URL,
    )

    assert response.status_code == 401
