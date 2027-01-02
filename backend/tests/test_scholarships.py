from datetime import date, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.database.session import Base, get_db
from app.main import app
from app.services.auth.models import UserRole
from app.services.auth.schemas import UserRegister
from app.services.auth.service import create_user
from app.services.scholarships.models import ConcessionType, ScholarshipScheme
from app.services.scholarships.service import (
    calculate_concession_amount,
)

BASE_URL = "/api/scholarships"


# ==========================================
# PART 1: TEST DATABASE FIXTURE
# ==========================================


@pytest.fixture
def client():
    test_url = settings.database_url.set(database="edufinance_test")

    assert test_url.database == "edufinance_test"

    engine = create_engine(test_url)

    try:
        with engine.connect() as connection:
            database_name = connection.execute(
                text("SELECT current_database()")
            ).scalar_one()

        assert database_name == "edufinance_test"

        testing_session = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=engine,
        )

        Base.metadata.create_all(bind=engine)

        def override_get_db():
            db = testing_session()

            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[get_db] = override_get_db

        with TestClient(app) as test_client:
            yield test_client

    finally:
        app.dependency_overrides.pop(get_db, None)

        if engine.url.database == "edufinance_test":
            with engine.connect() as connection:
                database_name = connection.execute(
                    text("SELECT current_database()")
                ).scalar_one()

            if database_name == "edufinance_test":
                Base.metadata.drop_all(bind=engine)

        engine.dispose()


# ==========================================
# PART 2: USER FIXTURES
# ==========================================


def create_test_user(client, role):
    unique_id = uuid4().hex

    email = f"{role.value}-{unique_id}@example.com"

    password = f"DemoTest@{unique_id}"

    data = UserRegister(
        name=f"Test {role.value}",
        email=email,
        password=password,
    )

    generator = app.dependency_overrides[get_db]()
    db = next(generator)

    try:
        user = create_user(
            db,
            data,
            role,
        )

        user_id = user.id

    finally:
        generator.close()

    response = client.post(
        "/api/auth/login",
        json={
            "email": email,
            "password": password,
        },
    )

    assert response.status_code == 200, response.text

    token = response.json()["access_token"]

    return {
        "id": user_id,
        "headers": {"Authorization": f"Bearer {token}"},
    }


@pytest.fixture
def admin(client):
    return create_test_user(client, UserRole.ADMIN)


@pytest.fixture
def accountant(client):
    return create_test_user(client, UserRole.ACCOUNTANT)


@pytest.fixture
def student(client):
    return create_test_user(client, UserRole.STUDENT)


@pytest.fixture
def another_student(client):
    return create_test_user(client, UserRole.STUDENT)


@pytest.fixture
def parent(client):
    return create_test_user(client, UserRole.PARENT)


# ==========================================
# PART 3: FEE ALLOCATION FIXTURE
# ==========================================


@pytest.fixture
def allocation(client, admin, student):
    headers = admin["headers"]

    response = client.post(
        "/api/fees/categories",
        headers=headers,
        json={
            "name": f"Tuition-{uuid4().hex[:8]}",
            "description": "Scholarship testing category",
        },
    )

    assert response.status_code == 201, response.text

    category_id = response.json()["id"]

    response = client.post(
        "/api/fees/structures",
        headers=headers,
        json={
            "name": "Scholarship Test Structure",
            "academic_year": "2026-2027",
            "program": "M.Tech Computer Engineering",
            "semester": 1,
        },
    )

    assert response.status_code == 201, response.text

    structure_id = response.json()["id"]

    response = client.post(
        f"/api/fees/structures/{structure_id}/items",
        headers=headers,
        json={
            "fee_category_id": category_id,
            "amount": "10000.00",
        },
    )

    assert response.status_code in (200, 201), response.text

    response = client.post(
        f"/api/fees/structures/{structure_id}/activate",
        headers=headers,
    )

    assert response.status_code == 200, response.text

    response = client.post(
        "/api/fees/allocations",
        headers=headers,
        json={
            "student_id": student["id"],
            "fee_structure_id": structure_id,
            "due_date": (date.today() + timedelta(days=30)).isoformat(),
        },
    )

    assert response.status_code == 201, response.text

    return response.json()


# ==========================================
# PART 4: SCHOLARSHIP HELPERS
# ==========================================


def scheme_payload(**overrides):
    data = {
        "name": f"Merit Scholarship {uuid4().hex[:8]}",
        "description": "Scholarship testing scheme",
        "concession_type": "percentage",
        "concession_value": "10.00",
    }

    data.update(overrides)

    return data


def create_scheme(client, admin, **overrides):
    response = client.post(
        f"{BASE_URL}/schemes",
        headers=admin["headers"],
        json=scheme_payload(**overrides),
    )

    assert response.status_code == 201, response.text

    return response.json()


@pytest.fixture
def scheme(client, admin):
    return create_scheme(client, admin)


def application_payload(scheme, allocation, **overrides):
    data = {
        "scheme_id": scheme["id"],
        "allocation_id": allocation["id"],
        "reason": "Requesting financial assistance for education.",
    }

    data.update(overrides)

    return data


def submit_application(
    client,
    student,
    scheme,
    allocation,
    **overrides,
):
    return client.post(
        f"{BASE_URL}/applications",
        headers=student["headers"],
        json=application_payload(
            scheme,
            allocation,
            **overrides,
        ),
    )


@pytest.fixture
def application(client, student, scheme, allocation):
    response = submit_application(
        client,
        student,
        scheme,
        allocation,
    )

    assert response.status_code == 201, response.text

    return response.json()


def review_application(
    client,
    reviewer,
    application,
    review_status="approved",
    remarks="Application reviewed successfully.",
):
    return client.post(
        f"{BASE_URL}/applications/{application['id']}/review",
        headers=reviewer["headers"],
        json={
            "status": review_status,
            "remarks": remarks,
        },
    )


def get_allocation(client, admin, allocation):
    response = client.get(
        f"/api/fees/allocations/{allocation['id']}",
        headers=admin["headers"],
    )

    assert response.status_code == 200, response.text

    return response.json()


# ==========================================
# PART 5: CONCESSION UNIT TESTS
# ==========================================


@pytest.mark.parametrize(
    "total, concession_type, value, expected",
    [
        (
            "10000.00",
            ConcessionType.FIXED,
            "2000.00",
            "2000.00",
        ),
        (
            "10000.00",
            ConcessionType.PERCENTAGE,
            "10.00",
            "1000.00",
        ),
        (
            "10000.00",
            ConcessionType.PERCENTAGE,
            "100.00",
            "10000.00",
        ),
        (
            "999.99",
            ConcessionType.PERCENTAGE,
            "12.50",
            "125.00",
        ),
        (
            "65000.00",
            ConcessionType.PERCENTAGE,
            "15.00",
            "9750.00",
        ),
    ],
)
def test_concession_calculation(
    total,
    concession_type,
    value,
    expected,
):
    result = calculate_concession_amount(
        Decimal(total),
        concession_type,
        Decimal(value),
    )

    assert result == Decimal(expected)


@pytest.mark.parametrize(
    "total, concession_type, value",
    [
        ("0", ConcessionType.FIXED, "100"),
        ("-100", ConcessionType.FIXED, "100"),
        ("10000", ConcessionType.FIXED, "0"),
        ("10000", ConcessionType.FIXED, "-100"),
        ("10000", ConcessionType.PERCENTAGE, "101"),
    ],
)
def test_invalid_concession_calculation(
    total,
    concession_type,
    value,
):
    with pytest.raises(ValueError):
        calculate_concession_amount(
            Decimal(total),
            concession_type,
            Decimal(value),
        )


# ==========================================
# PART 6: SCHEME MANAGEMENT TESTS
# ==========================================


def test_admin_creates_scheme(client, admin):
    result = create_scheme(client, admin)

    assert result["is_active"] is True
    assert result["concession_type"] == "percentage"


def test_accountant_creates_scheme(client, accountant):
    result = create_scheme(client, accountant)

    assert result["created_by"] == accountant["id"]


def test_duplicate_scheme(client, admin, scheme):
    response = client.post(
        f"{BASE_URL}/schemes",
        headers=admin["headers"],
        json=scheme_payload(name=scheme["name"]),
    )

    assert response.status_code == 409


def test_case_insensitive_duplicate(client, admin, scheme):
    response = client.post(
        f"{BASE_URL}/schemes",
        headers=admin["headers"],
        json=scheme_payload(name=scheme["name"].upper()),
    )

    assert response.status_code == 409


@pytest.mark.parametrize(
    "concession_type, value",
    [
        ("percentage", "101"),
        ("percentage", "0"),
        ("fixed", "-100"),
        ("fixed", "0"),
    ],
)
def test_invalid_scheme_value(
    client,
    admin,
    concession_type,
    value,
):
    response = client.post(
        f"{BASE_URL}/schemes",
        headers=admin["headers"],
        json=scheme_payload(
            concession_type=concession_type,
            concession_value=value,
        ),
    )

    assert response.status_code == 422


def test_student_cannot_create_scheme(client, student):
    response = client.post(
        f"{BASE_URL}/schemes",
        headers=student["headers"],
        json=scheme_payload(),
    )

    assert response.status_code == 403


def test_parent_cannot_list_schemes(client, parent):
    response = client.get(
        f"{BASE_URL}/schemes",
        headers=parent["headers"],
    )

    assert response.status_code == 403


def test_unauthenticated_access(client):
    response = client.get(f"{BASE_URL}/schemes")

    assert response.status_code == 401


def test_deactivate_scheme(client, admin, scheme):
    response = client.patch(
        f"{BASE_URL}/schemes/{scheme['id']}/status",
        headers=admin["headers"],
        json={"is_active": False},
    )

    assert response.status_code == 200
    assert response.json()["is_active"] is False


def test_student_sees_only_active_schemes(
    client,
    admin,
    student,
    scheme,
):
    inactive = create_scheme(client, admin)

    response = client.patch(
        f"{BASE_URL}/schemes/{inactive['id']}/status",
        headers=admin["headers"],
        json={"is_active": False},
    )

    assert response.status_code == 200

    response = client.get(
        f"{BASE_URL}/schemes",
        headers=student["headers"],
    )

    assert response.status_code == 200

    ids = [item["id"] for item in response.json()]

    assert scheme["id"] in ids
    assert inactive["id"] not in ids


# ==========================================
# PART 7: APPLICATION TESTS
# ==========================================


def test_submit_application(application):
    assert application["status"] == "pending"

    assert Decimal(application["approved_amount"]) == Decimal("0.00")


def test_pending_application_no_financial_change(
    client,
    admin,
    application,
    allocation,
):
    result = get_allocation(
        client,
        admin,
        allocation,
    )

    assert Decimal(result["concession_amount"]) == Decimal("0.00")

    assert Decimal(result["outstanding_amount"]) == Decimal("10000.00")


def test_duplicate_application(
    client,
    student,
    scheme,
    allocation,
    application,
):
    response = submit_application(
        client,
        student,
        scheme,
        allocation,
    )

    assert response.status_code == 409


def test_cannot_apply_for_other_student(
    client,
    another_student,
    scheme,
    allocation,
):
    response = submit_application(
        client,
        another_student,
        scheme,
        allocation,
    )

    assert response.status_code == 404


def test_cannot_apply_inactive_scheme(
    client,
    admin,
    student,
    scheme,
    allocation,
):
    response = client.patch(
        f"{BASE_URL}/schemes/{scheme['id']}/status",
        headers=admin["headers"],
        json={"is_active": False},
    )

    assert response.status_code == 200

    response = submit_application(
        client,
        student,
        scheme,
        allocation,
    )

    assert response.status_code == 409


def test_concession_exceeds_outstanding(
    client,
    admin,
    student,
    allocation,
):
    excessive_scheme = create_scheme(
        client,
        admin,
        concession_type="fixed",
        concession_value="15000.00",
    )

    response = submit_application(
        client,
        student,
        excessive_scheme,
        allocation,
    )

    assert response.status_code == 422


def test_student_cannot_view_other_application(
    client,
    another_student,
    application,
):
    response = client.get(
        f"{BASE_URL}/applications/{application['id']}",
        headers=another_student["headers"],
    )

    assert response.status_code == 404


def test_student_lists_own_applications(
    client,
    student,
    application,
):
    response = client.get(
        f"{BASE_URL}/my-applications",
        headers=student["headers"],
    )

    assert response.status_code == 200

    results = response.json()

    assert len(results) == 1
    assert results[0]["id"] == application["id"]


def test_student_cannot_list_all_applications(
    client,
    student,
):
    response = client.get(
        f"{BASE_URL}/applications",
        headers=student["headers"],
    )

    assert response.status_code == 403


# ==========================================
# PART 8: APPROVAL AND REJECTION TESTS
# ==========================================


def test_approve_application(
    client,
    admin,
    application,
):
    response = review_application(
        client,
        admin,
        application,
    )

    assert response.status_code == 200

    result = response.json()

    assert result["status"] == "approved"

    assert Decimal(result["approved_amount"]) == Decimal("1000.00")

    assert result["reviewed_by"] == admin["id"]
    assert result["reviewed_at"] is not None


def test_approval_updates_financial_balance(
    client,
    admin,
    application,
    allocation,
):
    response = review_application(
        client,
        admin,
        application,
    )

    assert response.status_code == 200

    result = get_allocation(
        client,
        admin,
        allocation,
    )

    assert Decimal(result["total_amount"]) == Decimal("10000.00")

    assert Decimal(result["paid_amount"]) == Decimal("0.00")

    assert Decimal(result["concession_amount"]) == Decimal("1000.00")

    assert Decimal(result["outstanding_amount"]) == Decimal("9000.00")


def test_accountant_can_approve(
    client,
    accountant,
    application,
):
    response = review_application(
        client,
        accountant,
        application,
    )

    assert response.status_code == 200

    assert response.json()["reviewed_by"] == accountant["id"]


def test_reject_application(
    client,
    admin,
    application,
    allocation,
):
    response = review_application(
        client,
        admin,
        application,
        review_status="rejected",
        remarks="Eligibility requirements not satisfied.",
    )

    assert response.status_code == 200

    assert response.json()["status"] == "rejected"

    result = get_allocation(
        client,
        admin,
        allocation,
    )

    assert Decimal(result["concession_amount"]) == Decimal("0.00")

    assert Decimal(result["outstanding_amount"]) == Decimal("10000.00")


def test_rejection_requires_remarks(
    client,
    admin,
    application,
):
    response = review_application(
        client,
        admin,
        application,
        review_status="rejected",
        remarks="",
    )

    assert response.status_code == 422


def test_cannot_review_twice(
    client,
    admin,
    application,
):
    first = review_application(
        client,
        admin,
        application,
    )

    assert first.status_code == 200

    second = review_application(
        client,
        admin,
        application,
    )

    assert second.status_code == 409


def test_student_cannot_approve(
    client,
    student,
    application,
):
    response = review_application(
        client,
        student,
        application,
    )

    assert response.status_code == 403


def test_full_scholarship_settles_allocation(
    client,
    admin,
    student,
    allocation,
):
    full_scheme = create_scheme(
        client,
        admin,
        concession_type="percentage",
        concession_value="100.00",
    )

    response = submit_application(
        client,
        student,
        full_scheme,
        allocation,
    )

    assert response.status_code == 201

    response = review_application(
        client,
        admin,
        response.json(),
    )

    assert response.status_code == 200

    result = get_allocation(
        client,
        admin,
        allocation,
    )

    assert result["status"] == "paid"

    assert Decimal(result["outstanding_amount"]) == Decimal("0.00")

    assert Decimal(result["paid_amount"]) == Decimal("0.00")


# ==========================================
# PART 9: PAYMENT INTEGRATION TESTS
# ==========================================


def test_payment_after_scholarship(
    client,
    admin,
    student,
    allocation,
    application,
):
    response = review_application(
        client,
        admin,
        application,
    )

    assert response.status_code == 200

    response = client.post(
        "/api/payments",
        headers=student["headers"],
        json={
            "allocation_id": allocation["id"],
            "amount": "9000.00",
            "payment_method": "upi",
            "idempotency_key": uuid4().hex,
            "simulation_result": "success",
        },
    )

    assert response.status_code == 201, response.text

    result = get_allocation(
        client,
        admin,
        allocation,
    )

    assert result["status"] == "paid"

    assert Decimal(result["paid_amount"]) == Decimal("9000.00")

    assert Decimal(result["concession_amount"]) == Decimal("1000.00")

    assert Decimal(result["outstanding_amount"]) == Decimal("0.00")


def test_overpayment_after_scholarship(
    client,
    admin,
    student,
    allocation,
    application,
):
    response = review_application(
        client,
        admin,
        application,
    )

    assert response.status_code == 200

    response = client.post(
        "/api/payments",
        headers=student["headers"],
        json={
            "allocation_id": allocation["id"],
            "amount": "10000.00",
            "payment_method": "upi",
            "idempotency_key": uuid4().hex,
            "simulation_result": "success",
        },
    )

    assert response.status_code == 422


def test_approval_rechecks_outstanding_balance(
    client,
    admin,
    student,
    allocation,
    application,
):
    response = client.post(
        "/api/payments",
        headers=student["headers"],
        json={
            "allocation_id": allocation["id"],
            "amount": "9500.00",
            "payment_method": "upi",
            "idempotency_key": uuid4().hex,
            "simulation_result": "success",
        },
    )

    assert response.status_code == 201

    response = review_application(
        client,
        admin,
        application,
    )

    assert response.status_code == 409

    result = get_allocation(
        client,
        admin,
        allocation,
    )

    assert Decimal(result["outstanding_amount"]) == Decimal("500.00")

    assert Decimal(result["concession_amount"]) == Decimal("0.00")

    response = client.get(
        f"{BASE_URL}/applications/{application['id']}",
        headers=admin["headers"],
    )

    assert response.status_code == 200
    assert response.json()["status"] == "pending"


# ==========================================
# PART 10: DASHBOARD TESTS
# ==========================================


def test_empty_summary(client, admin):
    response = client.get(
        f"{BASE_URL}/summary",
        headers=admin["headers"],
    )

    assert response.status_code == 200

    result = response.json()

    assert result["total_schemes"] == 0
    assert result["active_schemes"] == 0
    assert result["total_applications"] == 0
    assert result["pending_applications"] == 0
    assert result["approved_applications"] == 0
    assert result["rejected_applications"] == 0

    assert Decimal(result["total_concession_amount"]) == Decimal("0.00")


def test_summary_after_approval(
    client,
    admin,
    application,
):
    response = review_application(
        client,
        admin,
        application,
    )

    assert response.status_code == 200

    response = client.get(
        f"{BASE_URL}/summary",
        headers=admin["headers"],
    )

    assert response.status_code == 200

    result = response.json()

    assert result["total_schemes"] == 1
    assert result["active_schemes"] == 1
    assert result["total_applications"] == 1
    assert result["pending_applications"] == 0
    assert result["approved_applications"] == 1
    assert result["rejected_applications"] == 0

    assert Decimal(result["total_concession_amount"]) == Decimal("1000.00")


def test_student_cannot_access_summary(client, student):
    response = client.get(
        f"{BASE_URL}/summary",
        headers=student["headers"],
    )

    assert response.status_code == 403


def test_database_case_insensitive_scheme_uniqueness(
    client,
    admin,
    scheme,
):
    generator = app.dependency_overrides[get_db]()
    db = next(generator)

    try:
        duplicate = ScholarshipScheme(
            name=scheme["name"].upper(),
            description="Duplicate database test",
            concession_type=ConcessionType.PERCENTAGE,
            concession_value=Decimal("10.00"),
            is_active=True,
            created_by=admin["id"],
        )

        db.add(duplicate)

        with pytest.raises(IntegrityError):
            db.flush()

        db.rollback()

    finally:
        generator.close()
