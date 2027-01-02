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
from app.services.auth.models import UserRole
from app.services.auth.schemas import UserRegister
from app.services.auth.service import create_user

PASSWORD = "TestReceipt@2027"


# --------------------------------------------------
# Test database configuration
# --------------------------------------------------


@pytest.fixture
def client():
    test_url = settings.database_url.set(database="edufinance_test")

    assert test_url.database == "edufinance_test"

    engine = create_engine(test_url)

    with engine.connect() as connection:
        database_name = connection.execute(
            text("SELECT current_database()")
        ).scalar_one()

        assert database_name == "edufinance_test"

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


# --------------------------------------------------
# Helper functions
# --------------------------------------------------


def create_test_user(client, role):
    email = f"{role.value}-{uuid4().hex}@example.com"

    data = UserRegister(
        name=f"Test {role.value.title()}",
        email=email,
        password=PASSWORD,
    )

    db_generator = app.dependency_overrides[get_db]()

    db = next(db_generator)

    try:
        user = create_user(db, data, role)

        user_id = user.id

    finally:
        db_generator.close()

    response = client.post(
        "/api/auth/login",
        json={
            "email": email,
            "password": PASSWORD,
        },
    )

    assert response.status_code == 200, response.text

    token = response.json()["access_token"]

    return {
        "id": user_id,
        "headers": {"Authorization": f"Bearer {token}"},
    }


def create_test_allocation(client, admin, student):
    headers = admin["headers"]

    category_response = client.post(
        "/api/fees/categories",
        headers=headers,
        json={
            "name": f"Tuition {uuid4().hex[:8]}",
            "description": "Receipt testing category",
        },
    )

    assert category_response.status_code == 201, category_response.text

    category_id = category_response.json()["id"]

    structure_response = client.post(
        "/api/fees/structures",
        headers=headers,
        json={
            "name": f"Semester Fees {uuid4().hex[:8]}",
            "academic_year": "2026-2027",
            "program": "M.Tech CE",
            "semester": 1,
        },
    )

    assert structure_response.status_code == 201, structure_response.text

    structure_id = structure_response.json()["id"]

    item_response = client.post(
        f"/api/fees/structures/{structure_id}/items",
        headers=headers,
        json={
            "fee_category_id": category_id,
            "amount": "10000.00",
        },
    )

    assert item_response.status_code in (200, 201), item_response.text

    activate_response = client.post(
        f"/api/fees/structures/{structure_id}/activate",
        headers=headers,
    )

    assert activate_response.status_code == 200, activate_response.text

    allocation_response = client.post(
        "/api/fees/allocations",
        headers=headers,
        json={
            "student_id": student["id"],
            "fee_structure_id": structure_id,
            "due_date": (date.today() + timedelta(days=30)).isoformat(),
        },
    )

    assert allocation_response.status_code == 201, allocation_response.text

    return allocation_response.json()


def create_test_payment(
    client,
    student,
    allocation,
    amount="2000.00",
    result="success",
):
    response = client.post(
        "/api/payments",
        headers=student["headers"],
        json={
            "allocation_id": allocation["id"],
            "amount": amount,
            "payment_method": "upi",
            "idempotency_key": uuid4().hex,
            "simulation_result": result,
        },
    )

    assert response.status_code == 201, response.text

    return response.json()


def issue_receipt(client, user, payment):
    return client.post(
        "/api/receipts/generate",
        headers=user["headers"],
        json={
            "payment_id": payment["id"],
        },
    )


# --------------------------------------------------
# Fixtures
# --------------------------------------------------


@pytest.fixture
def admin(client):
    return create_test_user(client, UserRole.ADMIN)


@pytest.fixture
def student(client):
    return create_test_user(client, UserRole.STUDENT)


@pytest.fixture
def accountant(client):
    return create_test_user(client, UserRole.ACCOUNTANT)


@pytest.fixture
def parent(client):
    return create_test_user(client, UserRole.PARENT)


@pytest.fixture
def other_student(client):
    return create_test_user(client, UserRole.STUDENT)


@pytest.fixture
def allocation(client, admin, student):
    return create_test_allocation(
        client,
        admin,
        student,
    )


@pytest.fixture
def successful_payment(client, student, allocation):
    return create_test_payment(
        client,
        student,
        allocation,
    )


@pytest.fixture
def failed_payment(client, student, allocation):
    return create_test_payment(
        client,
        student,
        allocation,
        result="failure",
    )


@pytest.fixture
def receipt(client, student, successful_payment):
    response = issue_receipt(
        client,
        student,
        successful_payment,
    )

    assert response.status_code == 200, response.text

    return response.json()


# --------------------------------------------------
# Receipt generation tests
# --------------------------------------------------


def test_generate_receipt(
    client,
    student,
    successful_payment,
):
    response = issue_receipt(
        client,
        student,
        successful_payment,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["payment_id"] == successful_payment["id"]

    assert data["student_id"] == student["id"]

    assert Decimal(data["amount"]) == Decimal("2000.00")

    assert data["receipt_number"].startswith("REC-")

    assert data["payment_method"] == "upi"

    assert (
        data["transaction_reference"] == (successful_payment["transaction_reference"])
    )


def test_duplicate_receipt_prevention(
    client,
    student,
    successful_payment,
):
    first = issue_receipt(
        client,
        student,
        successful_payment,
    )

    second = issue_receipt(
        client,
        student,
        successful_payment,
    )

    assert first.status_code == 200

    assert second.status_code == 200

    assert first.json()["id"] == second.json()["id"]

    assert first.json()["receipt_number"] == (second.json()["receipt_number"])

    history = client.get(
        "/api/receipts/my-receipts",
        headers=student["headers"],
    )

    assert history.status_code == 200

    assert len(history.json()) == 1


def test_failed_payment_receipt_rejected(
    client,
    student,
    failed_payment,
):
    response = issue_receipt(
        client,
        student,
        failed_payment,
    )

    assert response.status_code == 409


def test_nonexistent_payment(
    client,
    student,
):
    response = client.post(
        "/api/receipts/generate",
        headers=student["headers"],
        json={"payment_id": 999999},
    )

    assert response.status_code == 404


@pytest.mark.parametrize("payment_id", [0, -1, "invalid"])
def test_invalid_payment_id(
    client,
    student,
    payment_id,
):
    response = client.post(
        "/api/receipts/generate",
        headers=student["headers"],
        json={"payment_id": payment_id},
    )

    assert response.status_code == 422


def test_admin_can_generate_receipt(
    client,
    admin,
    successful_payment,
):
    response = issue_receipt(
        client,
        admin,
        successful_payment,
    )

    assert response.status_code == 200


def test_accountant_can_generate_receipt(
    client,
    accountant,
    successful_payment,
):
    response = issue_receipt(
        client,
        accountant,
        successful_payment,
    )

    assert response.status_code == 200


# --------------------------------------------------
# Authorization and access control
# --------------------------------------------------


def test_unauthenticated_generation(
    client,
    successful_payment,
):
    response = client.post(
        "/api/receipts/generate",
        json={
            "payment_id": successful_payment["id"],
        },
    )

    assert response.status_code == 401


def test_parent_cannot_generate_receipt(
    client,
    parent,
    successful_payment,
):
    response = issue_receipt(
        client,
        parent,
        successful_payment,
    )

    assert response.status_code == 403


def test_student_cannot_generate_other_receipt(
    client,
    other_student,
    successful_payment,
):
    response = issue_receipt(
        client,
        other_student,
        successful_payment,
    )

    assert response.status_code == 404


def test_student_cannot_access_other_receipt(
    client,
    other_student,
    receipt,
):
    response = client.get(
        f"/api/receipts/{receipt['id']}",
        headers=other_student["headers"],
    )

    assert response.status_code == 404


def test_student_cannot_view_all_receipts(
    client,
    student,
):
    response = client.get(
        "/api/receipts",
        headers=student["headers"],
    )

    assert response.status_code == 403


def test_student_cannot_access_staff_summary(
    client,
    student,
):
    response = client.get(
        "/api/receipts/summary",
        headers=student["headers"],
    )

    assert response.status_code == 403


# --------------------------------------------------
# Receipt retrieval tests
# --------------------------------------------------


def test_student_receipt_history(
    client,
    student,
    receipt,
):
    response = client.get(
        "/api/receipts/my-receipts",
        headers=student["headers"],
    )

    assert response.status_code == 200

    assert len(response.json()) == 1

    assert response.json()[0]["id"] == receipt["id"]


def test_other_student_history_is_empty(
    client,
    other_student,
    receipt,
):
    response = client.get(
        "/api/receipts/my-receipts",
        headers=other_student["headers"],
    )

    assert response.status_code == 200

    assert response.json() == []


def test_admin_receipt_list(
    client,
    admin,
    receipt,
):
    response = client.get(
        "/api/receipts",
        headers=admin["headers"],
    )

    assert response.status_code == 200

    assert len(response.json()) == 1

    assert response.json()[0]["id"] == receipt["id"]


def test_accountant_receipt_list(
    client,
    accountant,
    receipt,
):
    response = client.get(
        "/api/receipts",
        headers=accountant["headers"],
    )

    assert response.status_code == 200

    assert len(response.json()) == 1


def test_receipt_details(
    client,
    student,
    receipt,
):
    response = client.get(
        f"/api/receipts/{receipt['id']}",
        headers=student["headers"],
    )

    assert response.status_code == 200

    assert response.json()["receipt_number"] == (receipt["receipt_number"])


def test_nonexistent_receipt(
    client,
    admin,
):
    response = client.get(
        "/api/receipts/999999",
        headers=admin["headers"],
    )

    assert response.status_code == 404


# --------------------------------------------------
# Search and filtering
# --------------------------------------------------


def test_search_receipt(
    client,
    admin,
    receipt,
):
    response = client.get(
        "/api/receipts",
        headers=admin["headers"],
        params={
            "search": receipt["receipt_number"],
        },
    )

    assert response.status_code == 200

    assert len(response.json()) == 1


def test_filter_receipt_by_student(
    client,
    admin,
    student,
    receipt,
):
    response = client.get(
        "/api/receipts",
        headers=admin["headers"],
        params={
            "student_id": student["id"],
        },
    )

    assert response.status_code == 200

    assert len(response.json()) == 1


def test_filter_receipt_by_payment(
    client,
    admin,
    receipt,
):
    response = client.get(
        "/api/receipts",
        headers=admin["headers"],
        params={
            "payment_id": receipt["payment_id"],
        },
    )

    assert response.status_code == 200

    assert len(response.json()) == 1


# --------------------------------------------------
# PDF download tests
# --------------------------------------------------


def test_download_receipt_pdf(
    client,
    student,
    receipt,
):
    response = client.get(
        f"/api/receipts/{receipt['id']}/download",
        headers=student["headers"],
    )

    assert response.status_code == 200

    assert response.headers["content-type"] == ("application/pdf")

    assert response.content.startswith(b"%PDF")

    assert len(response.content) > 500

    assert receipt["receipt_number"] in (response.headers["content-disposition"])

    assert response.headers["cache-control"] == ("private, no-store")


def test_admin_download_receipt(
    client,
    admin,
    receipt,
):
    response = client.get(
        f"/api/receipts/{receipt['id']}/download",
        headers=admin["headers"],
    )

    assert response.status_code == 200

    assert response.content.startswith(b"%PDF")


def test_unauthorized_pdf_download(
    client,
    other_student,
    receipt,
):
    response = client.get(
        f"/api/receipts/{receipt['id']}/download",
        headers=other_student["headers"],
    )

    assert response.status_code == 404


def test_parent_pdf_download_forbidden(
    client,
    parent,
    receipt,
):
    response = client.get(
        f"/api/receipts/{receipt['id']}/download",
        headers=parent["headers"],
    )

    assert response.status_code == 403


# --------------------------------------------------
# Financial summary tests
# --------------------------------------------------


def test_receipt_summary(
    client,
    admin,
    receipt,
):
    response = client.get(
        "/api/receipts/summary",
        headers=admin["headers"],
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total_receipts"] == 1

    assert Decimal(data["total_receipted_amount"]) == Decimal("2000.00")


def test_empty_receipt_summary(
    client,
    admin,
):
    response = client.get(
        "/api/receipts/summary",
        headers=admin["headers"],
    )

    assert response.status_code == 200

    assert response.json()["total_receipts"] == 0

    assert Decimal(response.json()["total_receipted_amount"]) == Decimal("0.00")


def test_failed_payment_not_in_receipt_summary(
    client,
    admin,
    student,
    failed_payment,
):
    response = issue_receipt(
        client,
        student,
        failed_payment,
    )

    assert response.status_code == 409

    summary = client.get(
        "/api/receipts/summary",
        headers=admin["headers"],
    )

    assert summary.status_code == 200

    assert summary.json()["total_receipts"] == 0
