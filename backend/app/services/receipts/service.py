from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.services.auth.models import User, UserRole
from app.services.payments.models import (
    Payment,
    PaymentStatus,
)
from app.services.receipts.models import Receipt

ALLOWED_ROLES = (
    UserRole.ADMIN,
    UserRole.ACCOUNTANT,
    UserRole.STUDENT,
)


def find_receipt_by_payment(
    db: Session,
    payment_id: int,
):
    return db.scalar(select(Receipt).where(Receipt.payment_id == payment_id))


def get_receipt(
    db: Session,
    receipt_id: int,
):
    receipt = db.get(
        Receipt,
        receipt_id,
    )

    if receipt is None:
        raise HTTPException(
            status_code=404,
            detail="Receipt not found",
        )

    return receipt


def get_authorized_receipt(
    db: Session,
    receipt_id: int,
    current_user: User,
):
    if current_user.role not in ALLOWED_ROLES:
        raise HTTPException(
            status_code=403,
            detail="Access denied",
        )

    receipt = get_receipt(
        db,
        receipt_id,
    )

    if current_user.role == UserRole.STUDENT and receipt.student_id != current_user.id:
        raise HTTPException(
            status_code=404,
            detail="Receipt not found",
        )

    return receipt


def generate_receipt(
    db: Session,
    payment_id: int,
    current_user: User,
):
    if current_user.role not in ALLOWED_ROLES:
        raise HTTPException(
            status_code=403,
            detail="Access denied",
        )

    try:
        query = select(Payment).where(Payment.id == payment_id)

        if current_user.role == UserRole.STUDENT:
            query = query.where(Payment.student_id == current_user.id)

        payment = db.scalar(query.with_for_update())

        if payment is None:
            raise HTTPException(
                status_code=404,
                detail="Payment not found",
            )

        if payment.status != PaymentStatus.SUCCESSFUL:
            raise HTTPException(
                status_code=409,
                detail=("Receipts can only be generated for successful payments"),
            )

        existing = find_receipt_by_payment(
            db,
            payment_id,
        )

        if existing is not None:
            receipt_id = existing.id

            db.commit()

            return get_receipt(
                db,
                receipt_id,
            )

        student = payment.student

        structure = payment.allocation.structure

        receipt = Receipt(
            payment_id=payment.id,
            student_id=payment.student_id,
            transaction_reference=(payment.transaction_reference),
            student_name=student.name,
            student_email=student.email,
            fee_structure_name=structure.name,
            program=structure.program,
            academic_year=structure.academic_year,
            semester=structure.semester,
            amount=payment.amount,
            payment_method=(payment.payment_method.value),
            payment_date=payment.processed_at,
        )

        db.add(receipt)

        db.flush()

        receipt_id = receipt.id

        db.commit()

        return get_receipt(
            db,
            receipt_id,
        )

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError as exc:
        db.rollback()

        existing = find_receipt_by_payment(
            db,
            payment_id,
        )

        if existing is not None:
            return get_authorized_receipt(
                db,
                existing.id,
                current_user,
            )

        raise HTTPException(
            status_code=409,
            detail="Receipt could not be generated",
        ) from exc

    except Exception:
        db.rollback()
        raise


def list_receipts(
    db: Session,
    student_id: int | None = None,
    payment_id: int | None = None,
    search: str | None = None,
):
    query = select(Receipt)

    if student_id is not None:
        query = query.where(Receipt.student_id == student_id)

    if payment_id is not None:
        query = query.where(Receipt.payment_id == payment_id)

    if search:
        query = query.where(
            Receipt.receipt_number.icontains(
                search,
                autoescape=True,
            )
            | Receipt.student_name.icontains(
                search,
                autoescape=True,
            )
            | Receipt.transaction_reference.icontains(
                search,
                autoescape=True,
            )
        )

    query = query.order_by(
        Receipt.issued_at.desc(),
        Receipt.id.desc(),
    )

    return list(db.scalars(query).all())


def list_student_receipts(
    db: Session,
    student_id: int,
):
    return list_receipts(
        db,
        student_id=student_id,
    )


def get_receipt_summary(
    db: Session,
):
    query = select(
        func.count(Receipt.id).label("total_receipts"),
        func.coalesce(
            func.sum(Receipt.amount),
            Decimal("0.00"),
        ).label("total_receipted_amount"),
    )

    result = db.execute(query).mappings().one()

    return dict(result)
