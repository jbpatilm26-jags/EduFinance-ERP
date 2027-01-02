from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.services.auth.models import User, UserRole
from app.services.fees.models import StudentFeeAllocation
from app.services.fees.service import (
    calculate_allocation_status,
)
from app.services.payments.gateway import (
    SimulatedPaymentGateway,
)
from app.services.payments.models import (
    Payment,
    PaymentMethod,
    PaymentStatus,
)
from app.services.payments.schemas import PaymentCreate

ZERO = Decimal("0.00")


# --------------------------------------------------
# Payment query helpers
# --------------------------------------------------


def payment_query():
    return select(Payment).options(
        selectinload(Payment.student),
        selectinload(Payment.allocation).selectinload(StudentFeeAllocation.structure),
    )


def find_existing_payment(
    db: Session,
    student_id: int,
    idempotency_key: str,
):
    return db.scalar(
        payment_query().where(
            Payment.student_id == student_id,
            Payment.idempotency_key == idempotency_key,
        )
    )


def validate_idempotent_request(
    payment: Payment,
    data: PaymentCreate,
):
    requested_status = (
        PaymentStatus.SUCCESSFUL
        if data.simulation_result == "success"
        else PaymentStatus.FAILED
    )

    if (
        payment.allocation_id != data.allocation_id
        or payment.amount != data.amount
        or payment.payment_method != data.payment_method
        or payment.status != requested_status
    ):
        raise HTTPException(
            status_code=409,
            detail=(
                "Idempotency key has already been used for a different payment request"
            ),
        )

    return payment


# --------------------------------------------------
# Retrieve individual payment
# --------------------------------------------------


def get_payment(
    db: Session,
    payment_id: int,
):
    payment = db.scalar(payment_query().where(Payment.id == payment_id))

    if payment is None:
        raise HTTPException(
            status_code=404,
            detail="Payment not found",
        )

    return payment


# --------------------------------------------------
# Create payment
# --------------------------------------------------


def create_payment(
    db: Session,
    data: PaymentCreate,
    student_id: int,
):
    try:
        # Lock the allocation to prevent concurrent
        # payments from exceeding the outstanding amount.

        allocation = db.scalar(
            select(StudentFeeAllocation)
            .where(StudentFeeAllocation.id == data.allocation_id)
            .with_for_update()
        )

        if allocation is None:
            raise HTTPException(
                status_code=404,
                detail="Fee allocation not found",
            )

        # Student ownership validation

        if allocation.student_id != student_id:
            raise HTTPException(
                status_code=404,
                detail="Fee allocation not found",
            )

        # Idempotency validation

        existing_payment = find_existing_payment(
            db,
            student_id,
            data.idempotency_key,
        )

        if existing_payment is not None:
            existing_id = validate_idempotent_request(
                existing_payment,
                data,
            ).id

            db.commit()

            return get_payment(db, existing_id)

        # Outstanding amount validation

        outstanding = allocation.outstanding_amount

        if outstanding <= ZERO:
            raise HTTPException(
                status_code=409,
                detail="This fee allocation is already paid",
            )

        if data.amount > outstanding:
            raise HTTPException(
                status_code=422,
                detail=(f"Payment amount exceeds outstanding balance of {outstanding}"),
            )

        # Simulated payment processing

        gateway_result = SimulatedPaymentGateway.process_payment(
            amount=data.amount,
            payment_method=data.payment_method,
            simulation_result=data.simulation_result,
        )

        payment = Payment(
            allocation_id=allocation.id,
            student_id=student_id,
            amount=data.amount,
            payment_method=data.payment_method,
            idempotency_key=data.idempotency_key,
            status=(
                PaymentStatus.SUCCESSFUL
                if gateway_result.successful
                else PaymentStatus.FAILED
            ),
            gateway_reference=(gateway_result.gateway_reference),
            failure_reason=gateway_result.failure_reason,
        )

        db.add(payment)

        # Update financial records only after success.

        if gateway_result.successful:
            allocation.paid_amount += data.amount

            allocation.status = calculate_allocation_status(
                allocation.total_amount,
                allocation.paid_amount,
                allocation.concession_amount,
            )

        db.flush()

        payment_id = payment.id

        # Payment and allocation are committed together.

        db.commit()

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError as exc:
        db.rollback()

        # Handle simultaneous requests using the same key.

        existing_payment = find_existing_payment(
            db,
            student_id,
            data.idempotency_key,
        )

        if existing_payment is not None:
            return validate_idempotent_request(
                existing_payment,
                data,
            )

        raise HTTPException(
            status_code=409,
            detail="Payment transaction could not be recorded",
        ) from exc

    except Exception:
        db.rollback()
        raise

    return get_payment(db, payment_id)


# --------------------------------------------------
# Staff payment history
# --------------------------------------------------


def list_payments(
    db: Session,
    student_id: int | None = None,
    allocation_id: int | None = None,
    payment_status: PaymentStatus | None = None,
    payment_method: PaymentMethod | None = None,
    search: str | None = None,
):
    query = payment_query()

    if student_id is not None:
        query = query.where(Payment.student_id == student_id)

    if allocation_id is not None:
        query = query.where(Payment.allocation_id == allocation_id)

    if payment_status is not None:
        query = query.where(Payment.status == payment_status)

    if payment_method is not None:
        query = query.where(Payment.payment_method == payment_method)

    if search and search.strip():
        query = query.where(
            Payment.transaction_reference.icontains(
                search.strip(),
                autoescape=True,
            )
        )

    query = query.order_by(
        Payment.created_at.desc(),
        Payment.id.desc(),
    )

    return list(db.scalars(query).all())


# --------------------------------------------------
# Student payment history
# --------------------------------------------------


def list_student_payments(
    db: Session,
    student_id: int,
):
    return list_payments(
        db,
        student_id=student_id,
    )


# --------------------------------------------------
# Role-based payment details
# --------------------------------------------------


def get_authorized_payment(
    db: Session,
    payment_id: int,
    current_user: User,
):
    if current_user.role not in (
        UserRole.ADMIN,
        UserRole.ACCOUNTANT,
        UserRole.STUDENT,
    ):
        raise HTTPException(
            status_code=403,
            detail="Access denied",
        )

    payment = get_payment(db, payment_id)

    if current_user.role == UserRole.STUDENT and payment.student_id != current_user.id:
        raise HTTPException(
            status_code=404,
            detail="Payment not found",
        )

    return payment


# --------------------------------------------------
# Financial dashboard statistics
# --------------------------------------------------


def get_payment_summary(db: Session):

    successful = Payment.status == PaymentStatus.SUCCESSFUL
    failed = Payment.status == PaymentStatus.FAILED

    query = select(
        func.count(Payment.id).label("total_transactions"),
        func.count(Payment.id).filter(successful).label("successful_transactions"),
        func.count(Payment.id).filter(failed).label("failed_transactions"),
        func.coalesce(
            func.sum(Payment.amount).filter(successful),
            ZERO,
        ).label("total_collected"),
        func.coalesce(
            func.sum(Payment.amount).filter(
                successful,
                Payment.payment_method == PaymentMethod.UPI,
            ),
            ZERO,
        ).label("upi_collected"),
        func.coalesce(
            func.sum(Payment.amount).filter(
                successful,
                Payment.payment_method == PaymentMethod.CARD,
            ),
            ZERO,
        ).label("card_collected"),
        func.coalesce(
            func.sum(Payment.amount).filter(
                successful,
                Payment.payment_method == PaymentMethod.NET_BANKING,
            ),
            ZERO,
        ).label("net_banking_collected"),
    )

    return dict(db.execute(query).mappings().one())
