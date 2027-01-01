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

STRUCTURES_URL = "/api/fees/structures"
CATEGORIES_URL = "/api/fees/categories"


# ==========================================
# TEST DATABASE FIXTURE
# ==========================================


@pytest.fixture
def client():

    test_url = settings.database_url.set(database="edufinance_test")

    if test_url.database != "edufinance_test":
        raise RuntimeError("Tests must use the dedicated test database")

    engine = create_engine(test_url)

    TestingSessionLocal = sessionmaker(
        bind=engine,
        autocommit=False,
        autoflush=False,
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


# ==========================================
# AUTHENTICATION HELPERS
# ==========================================


def get_auth_headers(client, role):

    email = f"{role.value}@structure-tests.example.com"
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


@pytest.fixture
def admin_headers(client):

    return get_auth_headers(
        client,
        UserRole.ADMIN,
    )


# ==========================================
# TEST DATA HELPERS
# ==========================================


def structure_payload(**overrides):

    data = {
        "name": "M.Tech CE Semester 1",
        "academic_year": "2026-2027",
        "program": "M.Tech Computer Engineering",
        "semester": 1,
    }

    data.update(overrides)

    return data


def create_test_structure(
    client,
    headers,
    **overrides,
):

    response = client.post(
        STRUCTURES_URL,
        json=structure_payload(**overrides),
        headers=headers,
    )

    assert response.status_code == 201, response.text

    return response.json()


def create_test_category(
    client,
    headers,
    name="Tuition Fee",
):

    response = client.post(
        CATEGORIES_URL,
        json={
            "name": name,
            "description": "Test fee category",
        },
        headers=headers,
    )

    assert response.status_code == 201, response.text

    return response.json()


def add_test_item(
    client,
    headers,
    structure_id,
    category_id,
    amount="50000.00",
):

    response = client.post(
        f"{STRUCTURES_URL}/{structure_id}/items",
        json={
            "fee_category_id": category_id,
            "amount": amount,
        },
        headers=headers,
    )

    assert response.status_code == 201, response.text

    return response.json()


def create_populated_structure(client, headers):

    structure = create_test_structure(
        client,
        headers,
    )

    category = create_test_category(
        client,
        headers,
    )

    item = add_test_item(
        client,
        headers,
        structure["id"],
        category["id"],
    )

    return structure, category, item


# ==========================================
# 1. CREATE FEE STRUCTURE
# ==========================================


def test_create_structure(client, admin_headers):

    structure = create_test_structure(
        client,
        admin_headers,
    )

    assert structure["status"] == "draft"
    assert structure["total_amount"] == "0.00"
    assert structure["items"] == []

    profile = client.get(
        "/api/auth/me",
        headers=admin_headers,
    )

    assert profile.status_code == 200

    assert structure["created_by"] == profile.json()["id"]


# ==========================================
# 2. DUPLICATE STRUCTURE
# ==========================================


def test_duplicate_structure(client, admin_headers):

    create_test_structure(
        client,
        admin_headers,
    )

    response = client.post(
        STRUCTURES_URL,
        json=structure_payload(),
        headers=admin_headers,
    )

    assert response.status_code == 409


# ==========================================
# 3. INVALID STRUCTURE DATA
# ==========================================


@pytest.mark.parametrize(
    "invalid_data",
    [
        {"semester": 0},
        {"semester": 13},
        {"academic_year": "2026-2029"},
        {"academic_year": "2026/2027"},
        {"name": ""},
        {"program": ""},
        {"created_by": 999},
        {"status": "active"},
    ],
)
def test_invalid_structure_data(
    client,
    admin_headers,
    invalid_data,
):

    response = client.post(
        STRUCTURES_URL,
        json=structure_payload(**invalid_data),
        headers=admin_headers,
    )

    assert response.status_code == 422


# ==========================================
# 4. LIST STRUCTURES
# ==========================================


def test_list_structures(client, admin_headers):

    create_test_structure(
        client,
        admin_headers,
    )

    create_test_structure(
        client,
        admin_headers,
        name="Semester 2 Structure",
        semester=2,
    )

    response = client.get(
        STRUCTURES_URL,
        headers=admin_headers,
    )

    assert response.status_code == 200
    assert len(response.json()) == 2


# ==========================================
# 5. FILTER STRUCTURES
# ==========================================


def test_filter_structures(client, admin_headers):

    create_test_structure(
        client,
        admin_headers,
    )

    create_test_structure(
        client,
        admin_headers,
        name="Semester 2 Structure",
        semester=2,
    )

    response = client.get(
        STRUCTURES_URL,
        params={
            "academic_year": "2026-2027",
            "semester": 1,
            "program": "Computer Engineering",
            "structure_status": "draft",
            "search": "M.Tech",
        },
        headers=admin_headers,
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["semester"] == 1


# ==========================================
# 6. GET STRUCTURE DETAILS
# ==========================================


def test_get_structure(client, admin_headers):

    structure = create_test_structure(
        client,
        admin_headers,
    )

    response = client.get(
        f"{STRUCTURES_URL}/{structure['id']}",
        headers=admin_headers,
    )

    assert response.status_code == 200
    assert response.json()["id"] == structure["id"]


# ==========================================
# 7. STRUCTURE NOT FOUND
# ==========================================


def test_structure_not_found(client, admin_headers):

    response = client.get(
        f"{STRUCTURES_URL}/999999",
        headers=admin_headers,
    )

    assert response.status_code == 404


# ==========================================
# 8. UPDATE DRAFT STRUCTURE
# ==========================================


def test_update_draft_structure(client, admin_headers):

    structure = create_test_structure(
        client,
        admin_headers,
    )

    response = client.patch(
        f"{STRUCTURES_URL}/{structure['id']}",
        json={
            "name": "Updated Fee Structure",
        },
        headers=admin_headers,
    )

    assert response.status_code == 200

    assert response.json()["name"] == "Updated Fee Structure"
    assert response.json()["status"] == "draft"


# ==========================================
# 9. ADD FEE COMPONENT
# ==========================================


def test_add_structure_item(client, admin_headers):

    structure, category, item = create_populated_structure(
        client,
        admin_headers,
    )

    assert item["fee_structure_id"] == structure["id"]
    assert item["fee_category_id"] == category["id"]
    assert item["amount"] == "50000.00"


# ==========================================
# 10. AUTOMATIC TOTAL CALCULATION
# ==========================================


def test_total_calculation(client, admin_headers):

    structure = create_test_structure(
        client,
        admin_headers,
    )

    components = [
        ("Tuition Fee", "50000.00"),
        ("Examination Fee", "2000.00"),
        ("Laboratory Fee", "5000.00"),
        ("Library Fee", "1000.00"),
        ("Development Fee", "7000.00"),
    ]

    for name, amount in components:
        category = create_test_category(
            client,
            admin_headers,
            name,
        )

        add_test_item(
            client,
            admin_headers,
            structure["id"],
            category["id"],
            amount,
        )

    response = client.get(
        f"{STRUCTURES_URL}/{structure['id']}",
        headers=admin_headers,
    )

    assert response.status_code == 200
    assert response.json()["total_amount"] == "65000.00"
    assert len(response.json()["items"]) == 5


# ==========================================
# 11. DUPLICATE FEE COMPONENT
# ==========================================


def test_duplicate_component(client, admin_headers):

    structure, category, _ = create_populated_structure(
        client,
        admin_headers,
    )

    response = client.post(
        f"{STRUCTURES_URL}/{structure['id']}/items",
        json={
            "fee_category_id": category["id"],
            "amount": "10000.00",
        },
        headers=admin_headers,
    )

    assert response.status_code == 409


# ==========================================
# 12. INVALID FEE AMOUNTS
# ==========================================


@pytest.mark.parametrize(
    "amount",
    [
        "-500.00",
        "0",
        "500.123",
        "10000000000.00",
    ],
)
def test_invalid_amount(
    client,
    admin_headers,
    amount,
):

    structure = create_test_structure(
        client,
        admin_headers,
    )

    category = create_test_category(
        client,
        admin_headers,
    )

    response = client.post(
        f"{STRUCTURES_URL}/{structure['id']}/items",
        json={
            "fee_category_id": category["id"],
            "amount": amount,
        },
        headers=admin_headers,
    )

    assert response.status_code == 422


# ==========================================
# 13. UPDATE FEE COMPONENT
# ==========================================


def test_update_component(client, admin_headers):

    structure, _, item = create_populated_structure(
        client,
        admin_headers,
    )

    response = client.patch(
        f"{STRUCTURES_URL}/{structure['id']}/items/{item['id']}",
        json={"amount": "55000.00"},
        headers=admin_headers,
    )

    assert response.status_code == 200
    assert response.json()["amount"] == "55000.00"

    details = client.get(
        f"{STRUCTURES_URL}/{structure['id']}",
        headers=admin_headers,
    )

    assert details.status_code == 200
    assert details.json()["total_amount"] == "55000.00"


# ==========================================
# 14. REMOVE FEE COMPONENT
# ==========================================


def test_remove_component(client, admin_headers):

    structure, _, item = create_populated_structure(
        client,
        admin_headers,
    )

    response = client.delete(
        f"{STRUCTURES_URL}/{structure['id']}/items/{item['id']}",
        headers=admin_headers,
    )

    assert response.status_code == 204

    details = client.get(
        f"{STRUCTURES_URL}/{structure['id']}",
        headers=admin_headers,
    )

    assert details.status_code == 200
    assert details.json()["items"] == []
    assert details.json()["total_amount"] == "0.00"


# ==========================================
# 15. INACTIVE FEE CATEGORY
# ==========================================


def test_inactive_category(client, admin_headers):

    structure = create_test_structure(
        client,
        admin_headers,
    )

    category = create_test_category(
        client,
        admin_headers,
    )

    deactivate = client.patch(
        f"{CATEGORIES_URL}/{category['id']}",
        json={"is_active": False},
        headers=admin_headers,
    )

    assert deactivate.status_code == 200

    response = client.post(
        f"{STRUCTURES_URL}/{structure['id']}/items",
        json={
            "fee_category_id": category["id"],
            "amount": "5000.00",
        },
        headers=admin_headers,
    )

    assert response.status_code == 409


# ==========================================
# 16. TOTAL AMOUNT LIMIT
# ==========================================


def test_total_amount_limit(client, admin_headers):

    structure = create_test_structure(
        client,
        admin_headers,
    )

    category1 = create_test_category(
        client,
        admin_headers,
        "Category One",
    )

    category2 = create_test_category(
        client,
        admin_headers,
        "Category Two",
    )

    add_test_item(
        client,
        admin_headers,
        structure["id"],
        category1["id"],
        "9999999999.99",
    )

    response = client.post(
        f"{STRUCTURES_URL}/{structure['id']}/items",
        json={
            "fee_category_id": category2["id"],
            "amount": "1.00",
        },
        headers=admin_headers,
    )

    assert response.status_code == 409


# ==========================================
# 17. EMPTY STRUCTURE ACTIVATION
# ==========================================


def test_activate_empty_structure(client, admin_headers):

    structure = create_test_structure(
        client,
        admin_headers,
    )

    response = client.post(
        f"{STRUCTURES_URL}/{structure['id']}/activate",
        headers=admin_headers,
    )

    assert response.status_code == 409


# ==========================================
# 18. SUCCESSFUL ACTIVATION
# ==========================================


def test_activate_structure(client, admin_headers):

    structure, _, _ = create_populated_structure(
        client,
        admin_headers,
    )

    response = client.post(
        f"{STRUCTURES_URL}/{structure['id']}/activate",
        headers=admin_headers,
    )

    assert response.status_code == 200
    assert response.json()["status"] == "active"


# ==========================================
# 19. ACTIVE STRUCTURE PROTECTION
# ==========================================


@pytest.mark.parametrize(
    "operation",
    [
        "update_structure",
        "add_item",
        "update_item",
        "remove_item",
        "activate_again",
    ],
)
def test_active_structure_protection(
    client,
    admin_headers,
    operation,
):

    structure, category, item = create_populated_structure(
        client,
        admin_headers,
    )

    base_url = f"{STRUCTURES_URL}/{structure['id']}"

    activate = client.post(
        f"{base_url}/activate",
        headers=admin_headers,
    )

    assert activate.status_code == 200

    if operation == "update_structure":
        response = client.patch(
            base_url,
            json={"name": "Modified Structure"},
            headers=admin_headers,
        )

    elif operation == "add_item":
        response = client.post(
            f"{base_url}/items",
            json={
                "fee_category_id": category["id"],
                "amount": "1000.00",
            },
            headers=admin_headers,
        )

    elif operation == "update_item":
        response = client.patch(
            f"{base_url}/items/{item['id']}",
            json={"amount": "60000.00"},
            headers=admin_headers,
        )

    elif operation == "remove_item":
        response = client.delete(
            f"{base_url}/items/{item['id']}",
            headers=admin_headers,
        )

    else:
        response = client.post(
            f"{base_url}/activate",
            headers=admin_headers,
        )

    assert response.status_code == 409


# ==========================================
# 20. ARCHIVE ACTIVE STRUCTURE
# ==========================================


def test_archive_structure(client, admin_headers):

    structure, _, _ = create_populated_structure(
        client,
        admin_headers,
    )

    base_url = f"{STRUCTURES_URL}/{structure['id']}"

    activate = client.post(
        f"{base_url}/activate",
        headers=admin_headers,
    )

    assert activate.status_code == 200

    response = client.post(
        f"{base_url}/archive",
        headers=admin_headers,
    )

    assert response.status_code == 200
    assert response.json()["status"] == "archived"


# ==========================================
# 21. ARCHIVE DRAFT STRUCTURE
# ==========================================


def test_archive_draft_structure(client, admin_headers):

    structure = create_test_structure(
        client,
        admin_headers,
    )

    response = client.post(
        f"{STRUCTURES_URL}/{structure['id']}/archive",
        headers=admin_headers,
    )

    assert response.status_code == 409


# ==========================================
# 22. REACTIVATE ARCHIVED STRUCTURE
# ==========================================


def test_reactivate_archived_structure(
    client,
    admin_headers,
):

    structure, _, _ = create_populated_structure(
        client,
        admin_headers,
    )

    base_url = f"{STRUCTURES_URL}/{structure['id']}"

    activate = client.post(
        f"{base_url}/activate",
        headers=admin_headers,
    )

    assert activate.status_code == 200

    archive = client.post(
        f"{base_url}/archive",
        headers=admin_headers,
    )

    assert archive.status_code == 200

    response = client.post(
        f"{base_url}/activate",
        headers=admin_headers,
    )

    assert response.status_code == 409


# ==========================================
# 23. ACCOUNTANT PERMISSIONS
# ==========================================


def test_accountant_access(client):

    headers = get_auth_headers(
        client,
        UserRole.ACCOUNTANT,
    )

    structure = create_test_structure(
        client,
        headers,
    )

    assert structure["status"] == "draft"

    response = client.get(
        STRUCTURES_URL,
        headers=headers,
    )

    assert response.status_code == 200


# ==========================================
# 24. UNAUTHORIZED ROLES
# ==========================================


@pytest.mark.parametrize(
    "role",
    [
        UserRole.STUDENT,
        UserRole.PARENT,
    ],
)
def test_unauthorized_roles(client, role):

    headers = get_auth_headers(
        client,
        role,
    )

    response = client.get(
        STRUCTURES_URL,
        headers=headers,
    )

    assert response.status_code == 403

    response = client.post(
        STRUCTURES_URL,
        json=structure_payload(),
        headers=headers,
    )

    assert response.status_code == 403


# ==========================================
# 25. MISSING AUTHENTICATION
# ==========================================


def test_missing_authentication(client):

    response = client.get(STRUCTURES_URL)

    assert response.status_code == 401
