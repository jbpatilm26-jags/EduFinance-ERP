from datetime import date, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.database.session import Base, get_db
from app.main import app
from app.services.auth.models import User, UserRole
from app.services.auth.schemas import UserRegister
from app.services.auth.service import create_user
from app.services.fees.models import StudentFeeAllocation
from app.services.fees.service import calculate_allocation_status

ALLOCATIONS_URL = "/api/fees/allocations"
STRUCTURES_URL = "/api/fees/structures"
CATEGORIES_URL = "/api/fees/categories"
MY_FEES_URL = "/api/fees/my-fees"


# ==========================================
# DATABASE AND TEST CLIENT FIXTURE
# ==========================================


@pytest.fixture
def client():
    test_url = settings.database_url.set(database="edufinance_test")

    if test_url.database != "edufinance_test":
        raise RuntimeError("Tests must use the dedicated test database")

    engine = create_engine(test_url)

    try:
        with engine.connect() as connection:
            database_name = connection.execute(
                text("SELECT current_database()")
            ).scalar_one()

            if database_name != "edufinance_test":
                raise RuntimeError("Unsafe database connection detected")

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

    finally:
        engine.dispose()


# ==========================================
# AUTHENTICATION HELPERS
# ==========================================


def create_test_user(client, role):
    email = f"{role.value}-{uuid4().hex}@example.com"
    password = f"Test@{uuid4().hex}"

    db_generator = app.dependency_overrides[get_db]()
    db = next(db_generator)

    try:
        user = create_user(
            db,
            UserRegister(
                name=f"Test {role.value}",
                email=email,
                password=password,
            ),
            role,
        )

        user_id = user.id

    finally:
        db_generator.close()

    response = client.post(
        "/api/auth/login",
        json={
            "email": email,
            "password": password,
        },
    )

    assert response.status_code == 200, response.text

    return {
        "id": user_id,
        "headers": {"Authorization": (f"Bearer {response.json()['access_token']}")},
    }


@pytest.fixture
def admin(client):
    return create_test_user(client, UserRole.ADMIN)


@pytest.fixture
def student(client):
    return create_test_user(client, UserRole.STUDENT)


@pytest.fixture
def accountant(client):
    return create_test_user(client, UserRole.ACCOUNTANT)


# ==========================================
# FEE STRUCTURE AND ALLOCATION HELPERS
# ==========================================
def create_test_structure(
    client,
    headers,
    activate=True,
):

    response = client.post(
        STRUCTURES_URL,
        headers=headers,
        json={
            "name": f"Fee Structure {uuid4().hex[:8]}",
            "academic_year": "2026-2027",
            "program": "M.Tech Computer Engineering",
            "semester": 1,
        },
    )

    assert response.status_code == 201, response.text

    structure = response.json()

    category_response = client.post(
        CATEGORIES_URL,
        headers=headers,
        json={
            "name": f"Tuition {uuid4().hex[:8]}",
            "description": "Test tuition fee",
        },
    )

    assert category_response.status_code == 201

    category = category_response.json()

    item_response = client.post(
        f"{STRUCTURES_URL}/{structure['id']}/items",
        headers=headers,
        json={
            "fee_category_id": category["id"],
            "amount": "65000.00",
        },
    )

    assert item_response.status_code == 201

    if activate:
        response = client.post(
            f"{STRUCTURES_URL}/{structure['id']}/activate",
            headers=headers,
        )

        assert response.status_code == 200, response.text

        structure = response.json()

    return structure


@pytest.fixture
def active_structure(client, admin):

    return create_test_structure(
        client,
        admin["headers"],
    )


def allocation_payload(
    student_id,
    structure_id,
    **overrides,
):

    payload = {
        "student_id": student_id,
        "fee_structure_id": structure_id,
        "due_date": (date.today() + timedelta(days=30)).isoformat(),
    }

    payload.update(overrides)

    return payload


def create_test_allocation(
    client,
    headers,
    student_id,
    structure_id,
):

    response = client.post(
        ALLOCATIONS_URL,
        headers=headers,
        json=allocation_payload(
            student_id,
            structure_id,
        ),
    )

    assert response.status_code == 201, response.text

    return response.json()


# ==========================================
# FUNCTIONAL TESTING
# ==========================================


def test_create_allocation(client, admin, student, active_structure):

    allocation = create_test_allocation(
        client,
        admin["headers"],
        student["id"],
        active_structure["id"],
    )

    assert allocation["student_id"] == student["id"]

    assert allocation["fee_structure_id"] == (active_structure["id"])

    assert Decimal(allocation["total_amount"]) == Decimal(65000)
    assert Decimal(allocation["paid_amount"]) == Decimal(0)
    assert Decimal(allocation["outstanding_amount"]) == Decimal(65000)

    assert allocation["status"] == "unpaid"
    assert allocation["allocated_by"] == admin["id"]

    assert allocation["student"]["id"] == student["id"]


def test_duplicate_allocation(client, admin, student, active_structure):

    create_test_allocation(
        client,
        admin["headers"],
        student["id"],
        active_structure["id"],
    )

    response = client.post(
        ALLOCATIONS_URL,
        headers=admin["headers"],
        json=allocation_payload(
            student["id"],
            active_structure["id"],
        ),
    )

    assert response.status_code == 409


def test_list_allocations(client, admin, student, active_structure):

    allocation = create_test_allocation(
        client,
        admin["headers"],
        student["id"],
        active_structure["id"],
    )

    response = client.get(
        ALLOCATIONS_URL,
        headers=admin["headers"],
    )

    assert response.status_code == 200
    assert len(response.json()) == 1

    assert response.json()[0]["id"] == allocation["id"]


def test_get_allocation_details(client, admin, student, active_structure):

    allocation = create_test_allocation(
        client,
        admin["headers"],
        student["id"],
        active_structure["id"],
    )

    response = client.get(
        f"{ALLOCATIONS_URL}/{allocation['id']}",
        headers=admin["headers"],
    )

    assert response.status_code == 200
    assert response.json()["id"] == allocation["id"]


def test_allocation_not_found(client, admin):

    response = client.get(
        f"{ALLOCATIONS_URL}/999999",
        headers=admin["headers"],
    )

    assert response.status_code == 404

    # ==========================================


# BUSINESS RULE VALIDATION
# ==========================================


def test_student_not_found(client, admin, active_structure):

    response = client.post(
        ALLOCATIONS_URL,
        headers=admin["headers"],
        json=allocation_payload(
            999999,
            active_structure["id"],
        ),
    )

    assert response.status_code == 404


def test_structure_not_found(client, admin, student):

    response = client.post(
        ALLOCATIONS_URL,
        headers=admin["headers"],
        json=allocation_payload(
            student["id"],
            999999,
        ),
    )

    assert response.status_code == 404


def test_non_student_allocation(client, admin, accountant, active_structure):

    response = client.post(
        ALLOCATIONS_URL,
        headers=admin["headers"],
        json=allocation_payload(
            accountant["id"],
            active_structure["id"],
        ),
    )

    assert response.status_code == 409


def test_inactive_student(client, admin, student, active_structure):

    db_generator = app.dependency_overrides[get_db]()
    db = next(db_generator)

    try:
        user = db.get(User, student["id"])
        user.is_active = False
        db.commit()

    finally:
        db_generator.close()

    response = client.post(
        ALLOCATIONS_URL,
        headers=admin["headers"],
        json=allocation_payload(
            student["id"],
            active_structure["id"],
        ),
    )

    assert response.status_code == 409


def test_draft_structure_allocation(client, admin, student):

    structure = create_test_structure(
        client,
        admin["headers"],
        activate=False,
    )

    response = client.post(
        ALLOCATIONS_URL,
        headers=admin["headers"],
        json=allocation_payload(
            student["id"],
            structure["id"],
        ),
    )

    assert response.status_code == 409


def test_archived_structure_allocation(client, admin, student, active_structure):

    response = client.post(
        f"{STRUCTURES_URL}/{active_structure['id']}/archive",
        headers=admin["headers"],
    )

    assert response.status_code == 200

    response = client.post(
        ALLOCATIONS_URL,
        headers=admin["headers"],
        json=allocation_payload(
            student["id"],
            active_structure["id"],
        ),
    )

    assert response.status_code == 409


def test_past_due_date(client, admin, student, active_structure):

    response = client.post(
        ALLOCATIONS_URL,
        headers=admin["headers"],
        json=allocation_payload(
            student["id"],
            active_structure["id"],
            due_date=(date.today() - timedelta(days=1)).isoformat(),
        ),
    )

    assert response.status_code == 422

    # ==========================================


# INPUT VALIDATION
# ==========================================


@pytest.mark.parametrize(
    "invalid_fields",
    [
        {"student_id": 0},
        {"fee_structure_id": -1},
        {"due_date": "invalid-date"},
        {"total_amount": "100.00"},
        {"paid_amount": "100.00"},
        {"status": "paid"},
        {"allocated_by": 999},
    ],
)
def test_invalid_allocation_data(
    client,
    admin,
    student,
    active_structure,
    invalid_fields,
):

    payload = allocation_payload(
        student["id"],
        active_structure["id"],
    )

    payload.update(invalid_fields)

    response = client.post(
        ALLOCATIONS_URL,
        headers=admin["headers"],
        json=payload,
    )

    assert response.status_code == 422

    # ==========================================


# ALLOCATION FILTERING
# ==========================================


@pytest.mark.parametrize(
    "filter_name, filter_value, expected_count",
    [
        ("student_id", "student", 1),
        ("fee_structure_id", "structure", 1),
        ("allocation_status", "unpaid", 1),
        ("allocation_status", "paid", 0),
        ("overdue_only", True, 0),
    ],
)
def test_allocation_filters(
    client,
    admin,
    student,
    active_structure,
    filter_name,
    filter_value,
    expected_count,
):

    create_test_allocation(
        client,
        admin["headers"],
        student["id"],
        active_structure["id"],
    )

    if filter_value == "student":
        filter_value = student["id"]

    elif filter_value == "structure":
        filter_value = active_structure["id"]

    response = client.get(
        ALLOCATIONS_URL,
        headers=admin["headers"],
        params={filter_name: filter_value},
    )

    assert response.status_code == 200
    assert len(response.json()) == expected_count


def test_overdue_allocation(client, admin, student, active_structure):

    allocation = create_test_allocation(
        client,
        admin["headers"],
        student["id"],
        active_structure["id"],
    )

    db_generator = app.dependency_overrides[get_db]()
    db = next(db_generator)

    try:
        record = db.get(
            StudentFeeAllocation,
            allocation["id"],
        )

        record.due_date = date.today() - timedelta(days=1)

        db.commit()

    finally:
        db_generator.close()

    response = client.get(
        ALLOCATIONS_URL,
        headers=admin["headers"],
        params={"overdue_only": True},
    )

    assert response.status_code == 200
    assert len(response.json()) == 1

    assert response.json()[0]["id"] == allocation["id"]

    # ==========================================


# SECURITY AND ROLE-BASED ACCESS
# ==========================================


def test_accountant_can_allocate(client, accountant, student, active_structure):

    allocation = create_test_allocation(
        client,
        accountant["headers"],
        student["id"],
        active_structure["id"],
    )

    assert allocation["allocated_by"] == accountant["id"]


def test_student_my_fees(client, admin, student, active_structure):

    allocation = create_test_allocation(
        client,
        admin["headers"],
        student["id"],
        active_structure["id"],
    )

    response = client.get(
        MY_FEES_URL,
        headers=student["headers"],
    )

    assert response.status_code == 200
    assert len(response.json()) == 1

    assert response.json()[0]["id"] == allocation["id"]


def test_student_data_isolation(client, admin, student, active_structure):

    second_student = create_test_user(
        client,
        UserRole.STUDENT,
    )

    first_allocation = create_test_allocation(
        client,
        admin["headers"],
        student["id"],
        active_structure["id"],
    )

    response = client.get(
        MY_FEES_URL,
        headers=second_student["headers"],
    )

    assert response.status_code == 200
    assert response.json() == []

    second_allocation = create_test_allocation(
        client,
        admin["headers"],
        second_student["id"],
        active_structure["id"],
    )

    first_response = client.get(
        MY_FEES_URL,
        headers=student["headers"],
    )

    second_response = client.get(
        MY_FEES_URL,
        headers=second_student["headers"],
    )

    assert first_response.status_code == 200
    assert second_response.status_code == 200

    assert len(first_response.json()) == 1
    assert len(second_response.json()) == 1

    assert first_response.json()[0]["id"] == first_allocation["id"]
    assert second_response.json()[0]["id"] == second_allocation["id"]


@pytest.mark.parametrize(
    "role",
    [
        UserRole.STUDENT,
        UserRole.PARENT,
    ],
)
def test_unauthorized_staff_operations(client, admin, student, active_structure, role):

    allocation = create_test_allocation(
        client,
        admin["headers"],
        student["id"],
        active_structure["id"],
    )

    user = create_test_user(client, role)

    response = client.get(
        ALLOCATIONS_URL,
        headers=user["headers"],
    )

    assert response.status_code == 403

    response = client.get(
        f"{ALLOCATIONS_URL}/{allocation['id']}",
        headers=user["headers"],
    )

    assert response.status_code == 403

    response = client.post(
        ALLOCATIONS_URL,
        headers=user["headers"],
        json=allocation_payload(
            student["id"],
            active_structure["id"],
        ),
    )

    assert response.status_code == 403


@pytest.mark.parametrize(
    "role",
    [
        UserRole.ADMIN,
        UserRole.ACCOUNTANT,
        UserRole.PARENT,
    ],
)
def test_my_fees_restricted_to_students(client, role):

    user = create_test_user(client, role)

    response = client.get(
        MY_FEES_URL,
        headers=user["headers"],
    )

    assert response.status_code == 403


@pytest.mark.parametrize(
    "endpoint",
    [
        ALLOCATIONS_URL,
        MY_FEES_URL,
        f"{ALLOCATIONS_URL}/1",
    ],
)
def test_missing_authentication(client, endpoint):

    response = client.get(endpoint)

    assert response.status_code == 401

    # ==========================================


# FINANCIAL STATUS UNIT TESTS
# ==========================================


@pytest.mark.parametrize(
    "total, paid, expected_status",
    [
        ("65000", "0", "unpaid"),
        ("65000", "25000", "partially_paid"),
        ("65000", "65000", "paid"),
    ],
)
def test_calculate_allocation_status(
    total,
    paid,
    expected_status,
):

    result = calculate_allocation_status(
        Decimal(total),
        Decimal(paid),
    )

    assert result.value == expected_status


@pytest.mark.parametrize(
    "total, paid",
    [
        ("65000", "-100"),
        ("65000", "70000"),
        ("0", "0"),
        ("-100", "0"),
    ],
)
def test_invalid_financial_amounts(total, paid):

    with pytest.raises(ValueError):
        calculate_allocation_status(
            Decimal(total),
            Decimal(paid),
        )


@pytest.mark.parametrize(
    "role",
    [UserRole.ADMIN, UserRole.ACCOUNTANT],
)
def test_student_lookup_allowed(client, role):
    staff = create_test_user(client, role)

    student = create_test_user(client, UserRole.STUDENT)

    parent = create_test_user(client, UserRole.PARENT)

    inactive = create_test_user(client, UserRole.STUDENT)

    db_generator = app.dependency_overrides[get_db]()
    db = next(db_generator)

    try:
        user = db.get(User, inactive["id"])
        user.is_active = False
        db.commit()
    finally:
        db_generator.close()

    response = client.get(
        "/api/fees/students",
        headers=staff["headers"],
    )

    assert response.status_code == 200

    records = response.json()
    ids = {item["id"] for item in records}

    assert student["id"] in ids
    assert parent["id"] not in ids
    assert inactive["id"] not in ids
    assert staff["id"] not in ids

    for item in records:
        assert set(item.keys()) == {"id", "name", "email"}


@pytest.mark.parametrize(
    "role",
    [UserRole.STUDENT, UserRole.PARENT],
)
def test_student_lookup_forbidden(client, role):
    user = create_test_user(client, role)

    response = client.get(
        "/api/fees/students",
        headers=user["headers"],
    )

    assert response.status_code == 403


def test_student_lookup_requires_authentication(client):
    response = client.get("/api/fees/students")

    assert response.status_code == 401
