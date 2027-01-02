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
from app.services.payments.gateway import (
    SimulatedPaymentGateway,
)
from app.services.payments.models import PaymentMethod

# ==================================================
# TEST DATABASE FIXTURE
# ==================================================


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


# ==================================================
# TEST USER HELPER
# ==================================================


def create_test_user(client, role):
    email = f"{role.value}-{uuid4().hex}@example.com"

    password = f"DemoTest@{uuid4().hex}"

    data = UserRegister(
        name=f"Test {role.value.title()}",
        email=email,
        password=password,
    )

    generator = app.dependency_overrides[get_db]()

    db = next(generator)

    try:
        user = create_user(db, data, role)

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


# ==================================================
# USER FIXTURES
# ==================================================


@pytest.fixture
def admin(client):
    return create_test_user(
        client,
        UserRole.ADMIN,
    )


@pytest.fixture
def student(client):
    return create_test_user(
        client,
        UserRole.STUDENT,
    )


@pytest.fixture
def accountant(client):
    return create_test_user(
        client,
        UserRole.ACCOUNTANT,
    )


@pytest.fixture
def parent(client):
    return create_test_user(
        client,
        UserRole.PARENT,
    )


# ==================================================
# CREATE TEST FEE ALLOCATION
# ==================================================


@pytest.fixture
def allocation(client, admin, student):
    headers = admin["headers"]

    category_response = client.post(
        "/api/fees/categories",
        headers=headers,
        json={
            "name": f"Tuition {uuid4().hex[:8]}",
            "description": "Payment testing category",
        },
    )

    assert category_response.status_code == 201, category_response.text

    category_id = category_response.json()["id"]

    structure_response = client.post(
        "/api/fees/structures",
        headers=headers,
        json={
            "name": "Payment Test Structure",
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

    assert item_response.status_code in (
        200,
        201,
    ), item_response.text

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


# ==================================================
# PAYMENT HELPERS
# ==================================================


def payment_payload(allocation_id, **overrides):
    data = {
        "allocation_id": allocation_id,
        "amount": "2000.00",
        "payment_method": "upi",
        "idempotency_key": uuid4().hex,
        "simulation_result": "success",
    }

    data.update(overrides)

    return data


def make_payment(
    client,
    student,
    allocation,
    **overrides,
):
    return client.post(
        "/api/payments",
        headers=student["headers"],
        json=payment_payload(
            allocation["id"],
            **overrides,
        ),
    )


def get_student_allocation(
    client,
    student,
    allocation_id,
):
    response = client.get(
        "/api/fees/my-fees",
        headers=student["headers"],
    )

    assert response.status_code == 200

    return next(item for item in response.json() if item["id"] == allocation_id)


# ==================================================
# UNIT TESTS: SIMULATED GATEWAY
# ==================================================


@pytest.mark.parametrize(
    "method",
    [
        PaymentMethod.UPI,
        PaymentMethod.CARD,
        PaymentMethod.NET_BANKING,
    ],
)
def test_gateway_success(method):
    result = SimulatedPaymentGateway.process_payment(
        amount=Decimal("1000.00"),
        payment_method=method,
        simulation_result="success",
    )

    assert result.successful is True
    assert result.gateway_reference is not None
    assert result.failure_reason is None


def test_gateway_failure():
    result = SimulatedPaymentGateway.process_payment(
        amount=Decimal("1000.00"),
        payment_method=PaymentMethod.UPI,
        simulation_result="failure",
    )

    assert result.successful is False
    assert result.gateway_reference is None
    assert result.failure_reason is not None


def test_gateway_invalid_amount():
    result = SimulatedPaymentGateway.process_payment(
        amount=Decimal("0.00"),
        payment_method=PaymentMethod.UPI,
    )

    assert result.successful is False


# ==================================================
# SUCCESSFUL PAYMENT TESTS
# ==================================================


def test_successful_partial_payment(
    client,
    student,
    allocation,
):
    response = make_payment(
        client,
        student,
        allocation,
    )

    assert response.status_code == 201, response.text

    data = response.json()

    assert data["status"] == "successful"

    assert Decimal(data["amount"]) == Decimal("2000.00")

    assert data["gateway_reference"] is not None

    assert data["failure_reason"] is None

    assert Decimal(data["allocation"]["paid_amount"]) == Decimal("2000.00")

    assert Decimal(data["allocation"]["outstanding_amount"]) == Decimal("8000.00")

    assert data["allocation"]["status"] == "partially_paid"


def test_successful_full_payment(
    client,
    student,
    allocation,
):
    response = make_payment(
        client,
        student,
        allocation,
        amount="10000.00",
    )

    assert response.status_code == 201

    data = response.json()

    assert data["status"] == "successful"

    assert data["allocation"]["status"] == "paid"

    assert Decimal(data["allocation"]["outstanding_amount"]) == Decimal("0.00")


def test_multiple_partial_payments(
    client,
    student,
    allocation,
):
    first = make_payment(
        client,
        student,
        allocation,
        amount="3000.00",
    )

    second = make_payment(
        client,
        student,
        allocation,
        amount="7000.00",
    )

    assert first.status_code == 201
    assert second.status_code == 201

    updated = get_student_allocation(
        client,
        student,
        allocation["id"],
    )

    assert Decimal(updated["paid_amount"]) == Decimal("10000.00")

    assert updated["status"] == "paid"


@pytest.mark.parametrize(
    "method",
    ["upi", "card", "net_banking"],
)
def test_supported_payment_methods(
    client,
    student,
    allocation,
    method,
):
    response = make_payment(
        client,
        student,
        allocation,
        payment_method=method,
    )

    assert response.status_code == 201

    assert response.json()["payment_method"] == method


# ==================================================
# FAILED PAYMENT TESTS
# ==================================================


def test_failed_payment_recorded(
    client,
    student,
    allocation,
):
    response = make_payment(
        client,
        student,
        allocation,
        simulation_result="failure",
    )

    assert response.status_code == 201

    data = response.json()

    assert data["status"] == "failed"
    assert data["gateway_reference"] is None
    assert data["failure_reason"] is not None


def test_failed_payment_does_not_change_balance(
    client,
    student,
    allocation,
):
    response = make_payment(
        client,
        student,
        allocation,
        simulation_result="failure",
    )

    assert response.status_code == 201

    updated = get_student_allocation(
        client,
        student,
        allocation["id"],
    )

    assert Decimal(updated["paid_amount"]) == Decimal("0.00")

    assert Decimal(updated["outstanding_amount"]) == Decimal("10000.00")

    assert updated["status"] == "unpaid"


# ==================================================
# IDEMPOTENCY TESTS
# ==================================================


def test_duplicate_payment_same_key(
    client,
    student,
    allocation,
):
    payload = payment_payload(allocation["id"])

    first = client.post(
        "/api/payments",
        headers=student["headers"],
        json=payload,
    )

    second = client.post(
        "/api/payments",
        headers=student["headers"],
        json=payload,
    )

    assert first.status_code == 201
    assert second.status_code == 201

    assert first.json()["id"] == second.json()["id"]

    assert (
        first.json()["transaction_reference"] == second.json()["transaction_reference"]
    )

    updated = get_student_allocation(
        client,
        student,
        allocation["id"],
    )

    assert Decimal(updated["paid_amount"]) == Decimal("2000.00")

    history = client.get(
        "/api/payments/my-payments",
        headers=student["headers"],
    )

    assert history.status_code == 200
    assert len(history.json()) == 1


@pytest.mark.parametrize(
    "changed_data",
    [
        {"amount": "3000.00"},
        {"payment_method": "card"},
        {"simulation_result": "failure"},
    ],
)
def test_idempotency_conflict(
    client,
    student,
    allocation,
    changed_data,
):
    payload = payment_payload(allocation["id"])

    first = client.post(
        "/api/payments",
        headers=student["headers"],
        json=payload,
    )

    assert first.status_code == 201

    payload.update(changed_data)

    second = client.post(
        "/api/payments",
        headers=student["headers"],
        json=payload,
    )

    assert second.status_code == 409


def test_replay_after_full_payment(
    client,
    student,
    allocation,
):
    payload = payment_payload(
        allocation["id"],
        amount="10000.00",
    )

    first = client.post(
        "/api/payments",
        headers=student["headers"],
        json=payload,
    )

    second = client.post(
        "/api/payments",
        headers=student["headers"],
        json=payload,
    )

    assert first.status_code == 201
    assert second.status_code == 201

    assert first.json()["id"] == second.json()["id"]


def test_failed_payment_replay(
    client,
    student,
    allocation,
):
    payload = payment_payload(
        allocation["id"],
        simulation_result="failure",
    )

    first = client.post(
        "/api/payments",
        headers=student["headers"],
        json=payload,
    )

    second = client.post(
        "/api/payments",
        headers=student["headers"],
        json=payload,
    )

    assert first.status_code == 201
    assert second.status_code == 201

    assert first.json()["id"] == second.json()["id"]

    assert second.json()["status"] == "failed"


# ==================================================
# FINANCIAL VALIDATION TESTS
# ==================================================


def test_overpayment_rejected(
    client,
    student,
    allocation,
):
    response = make_payment(
        client,
        student,
        allocation,
        amount="15000.00",
    )

    assert response.status_code == 422

    updated = get_student_allocation(
        client,
        student,
        allocation["id"],
    )

    assert Decimal(updated["paid_amount"]) == Decimal("0.00")


def test_payment_after_full_settlement(
    client,
    student,
    allocation,
):
    first = make_payment(
        client,
        student,
        allocation,
        amount="10000.00",
    )

    assert first.status_code == 201

    second = make_payment(
        client,
        student,
        allocation,
        amount="1000.00",
    )

    assert second.status_code == 409


@pytest.mark.parametrize(
    "amount",
    [
        "0.00",
        "-100.00",
        "100.123",
        "1000000000000.00",
        "NaN",
        "Infinity",
    ],
)
def test_invalid_payment_amount(
    client,
    student,
    allocation,
    amount,
):
    response = make_payment(
        client,
        student,
        allocation,
        amount=amount,
    )

    assert response.status_code == 422


def test_invalid_payment_method(
    client,
    student,
    allocation,
):
    response = make_payment(
        client,
        student,
        allocation,
        payment_method="invalid_method",
    )

    assert response.status_code == 422


def test_invalid_simulation_result(
    client,
    student,
    allocation,
):
    response = make_payment(
        client,
        student,
        allocation,
        simulation_result="unknown",
    )

    assert response.status_code == 422


def test_missing_allocation(
    client,
    student,
):
    response = client.post(
        "/api/payments",
        headers=student["headers"],
        json=payment_payload(999999),
    )

    assert response.status_code == 404


# ==================================================
# AUTHENTICATION AND AUTHORIZATION
# ==================================================


def test_payment_requires_authentication(
    client,
    allocation,
):
    response = client.post(
        "/api/payments",
        json=payment_payload(allocation["id"]),
    )

    assert response.status_code == 401


def test_admin_cannot_make_student_payment(
    client,
    admin,
    allocation,
):
    response = client.post(
        "/api/payments",
        headers=admin["headers"],
        json=payment_payload(allocation["id"]),
    )

    assert response.status_code == 403


def test_accountant_cannot_make_student_payment(
    client,
    accountant,
    allocation,
):
    response = client.post(
        "/api/payments",
        headers=accountant["headers"],
        json=payment_payload(allocation["id"]),
    )

    assert response.status_code == 403


def test_parent_cannot_make_payment(
    client,
    parent,
    allocation,
):
    response = client.post(
        "/api/payments",
        headers=parent["headers"],
        json=payment_payload(allocation["id"]),
    )

    assert response.status_code == 403


def test_student_cannot_pay_another_student_fee(
    client,
    allocation,
):
    another_student = create_test_user(
        client,
        UserRole.STUDENT,
    )

    response = client.post(
        "/api/payments",
        headers=another_student["headers"],
        json=payment_payload(allocation["id"]),
    )

    assert response.status_code == 404


def test_student_cannot_view_all_payments(
    client,
    student,
):
    response = client.get(
        "/api/payments",
        headers=student["headers"],
    )

    assert response.status_code == 403


def test_student_cannot_view_staff_summary(
    client,
    student,
):
    response = client.get(
        "/api/payments/summary",
        headers=student["headers"],
    )

    assert response.status_code == 403


def test_parent_cannot_view_all_payments(
    client,
    parent,
):
    response = client.get(
        "/api/payments",
        headers=parent["headers"],
    )

    assert response.status_code == 403


# ==================================================
# PAYMENT HISTORY AND DETAILS
# ==================================================


def test_student_payment_history(
    client,
    student,
    allocation,
):
    make_payment(
        client,
        student,
        allocation,
    )

    response = client.get(
        "/api/payments/my-payments",
        headers=student["headers"],
    )

    assert response.status_code == 200
    assert len(response.json()) == 1

    assert response.json()[0]["student_id"] == student["id"]


def test_student_history_isolation(
    client,
    student,
    allocation,
):
    make_payment(
        client,
        student,
        allocation,
    )

    another_student = create_test_user(
        client,
        UserRole.STUDENT,
    )

    response = client.get(
        "/api/payments/my-payments",
        headers=another_student["headers"],
    )

    assert response.status_code == 200
    assert response.json() == []


def test_student_can_view_own_payment(
    client,
    student,
    allocation,
):
    payment = make_payment(
        client,
        student,
        allocation,
    ).json()

    response = client.get(
        f"/api/payments/{payment['id']}",
        headers=student["headers"],
    )

    assert response.status_code == 200

    assert response.json()["id"] == payment["id"]


def test_student_cannot_view_another_payment(
    client,
    student,
    allocation,
):
    payment = make_payment(
        client,
        student,
        allocation,
    ).json()

    another_student = create_test_user(
        client,
        UserRole.STUDENT,
    )

    response = client.get(
        f"/api/payments/{payment['id']}",
        headers=another_student["headers"],
    )

    assert response.status_code == 404


def test_admin_can_view_all_payments(
    client,
    admin,
    student,
    allocation,
):
    make_payment(
        client,
        student,
        allocation,
    )

    response = client.get(
        "/api/payments",
        headers=admin["headers"],
    )

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_accountant_can_view_all_payments(
    client,
    accountant,
    student,
    allocation,
):
    make_payment(
        client,
        student,
        allocation,
    )

    response = client.get(
        "/api/payments",
        headers=accountant["headers"],
    )

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_admin_can_view_payment_details(
    client,
    admin,
    student,
    allocation,
):
    payment = make_payment(
        client,
        student,
        allocation,
    ).json()

    response = client.get(
        f"/api/payments/{payment['id']}",
        headers=admin["headers"],
    )

    assert response.status_code == 200

    assert response.json()["student"]["id"] == student["id"]


def test_payment_not_found(
    client,
    admin,
):
    response = client.get(
        "/api/payments/999999",
        headers=admin["headers"],
    )

    assert response.status_code == 404


# ==================================================
# STAFF DASHBOARD AND FILTERING
# ==================================================


def test_payment_summary(
    client,
    admin,
    student,
    allocation,
):
    first = make_payment(
        client,
        student,
        allocation,
        amount="2000.00",
        payment_method="upi",
    )

    second = make_payment(
        client,
        student,
        allocation,
        amount="3000.00",
        payment_method="card",
    )

    third = make_payment(
        client,
        student,
        allocation,
        amount="1000.00",
        payment_method="net_banking",
        simulation_result="failure",
    )

    assert first.status_code == 201
    assert second.status_code == 201
    assert third.status_code == 201

    response = client.get(
        "/api/payments/summary",
        headers=admin["headers"],
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total_transactions"] == 3
    assert data["successful_transactions"] == 2
    assert data["failed_transactions"] == 1

    assert Decimal(data["total_collected"]) == Decimal("5000.00")

    assert Decimal(data["upi_collected"]) == Decimal("2000.00")

    assert Decimal(data["card_collected"]) == Decimal("3000.00")

    assert Decimal(data["net_banking_collected"]) == Decimal("0.00")


def test_filter_payments_by_status(
    client,
    admin,
    student,
    allocation,
):
    make_payment(
        client,
        student,
        allocation,
    )

    make_payment(
        client,
        student,
        allocation,
        simulation_result="failure",
    )

    response = client.get(
        "/api/payments",
        headers=admin["headers"],
        params={
            "payment_status": "failed",
        },
    )

    assert response.status_code == 200

    assert len(response.json()) == 1

    assert response.json()[0]["status"] == "failed"


def test_filter_payments_by_method(
    client,
    admin,
    student,
    allocation,
):
    make_payment(
        client,
        student,
        allocation,
        payment_method="upi",
    )

    make_payment(
        client,
        student,
        allocation,
        payment_method="card",
    )

    response = client.get(
        "/api/payments",
        headers=admin["headers"],
        params={
            "payment_method": "card",
        },
    )

    assert response.status_code == 200

    assert len(response.json()) == 1

    assert response.json()[0]["payment_method"] == "card"


def test_search_payment_reference(
    client,
    admin,
    student,
    allocation,
):
    payment = make_payment(
        client,
        student,
        allocation,
    ).json()

    response = client.get(
        "/api/payments",
        headers=admin["headers"],
        params={
            "search": payment["transaction_reference"],
        },
    )

    assert response.status_code == 200

    assert len(response.json()) == 1

    assert response.json()[0]["id"] == payment["id"]
