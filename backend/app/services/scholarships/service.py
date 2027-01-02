from contextlib import contextmanager
from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.services.auth.models import User, UserRole
from app.services.fees.models import StudentFeeAllocation
from app.services.fees.service import calculate_allocation_status
from app.services.scholarships.models import (
    ConcessionType,
    ScholarshipApplication,
    ScholarshipScheme,
    ScholarshipStatus,
)
from app.services.scholarships.schemas import (
    ScholarshipApplicationCreate,
    ScholarshipReview,
    ScholarshipSchemeCreate,
    ScholarshipSchemeStatusUpdate,
)

ZERO = Decimal("0.00")
HUNDRED = Decimal("100.00")
MONEY_PRECISION = Decimal("0.01")

STAFF_ROLES = {
    UserRole.ADMIN,
    UserRole.ACCOUNTANT,
}

VIEWER_ROLES = STAFF_ROLES | {
    UserRole.STUDENT,
}


# ==========================================
# PART 1: REUSABLE TRANSACTION MANAGEMENT
# ==========================================


@contextmanager
def managed_transaction(
    db: Session,
    conflict_message: str,
):
    try:
        yield

        db.commit()

    except IntegrityError as exc:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=conflict_message,
        ) from exc

    except Exception:
        db.rollback()
        raise


def get_required_record(
    record,
    detail: str,
):
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=detail,
        )

    return record


# ==========================================
# PART 2: SCHOLARSHIP SCHEME MANAGEMENT
# ==========================================


def find_scheme_by_name(
    db: Session,
    name: str,
):
    return db.scalar(
        select(ScholarshipScheme).where(
            func.lower(ScholarshipScheme.name) == func.lower(name)
        )
    )


def create_scheme(
    db: Session,
    data: ScholarshipSchemeCreate,
    created_by: int,
):
    with managed_transaction(
        db,
        "Unable to create scholarship scheme",
    ):
        if find_scheme_by_name(db, data.name) is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Scholarship scheme already exists",
            )

        scheme = ScholarshipScheme(
            **data.model_dump(),
            is_active=True,
            created_by=created_by,
        )

        db.add(scheme)
        db.flush()

    db.refresh(scheme)

    return scheme


def get_scheme(
    db: Session,
    scheme_id: int,
):
    return get_required_record(
        db.get(ScholarshipScheme, scheme_id),
        "Scholarship scheme not found",
    )


def get_locked_scheme(
    db: Session,
    scheme_id: int,
):
    statement = (
        select(ScholarshipScheme)
        .where(ScholarshipScheme.id == scheme_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )

    return get_required_record(
        db.scalar(statement),
        "Scholarship scheme not found",
    )


def list_schemes(
    db: Session,
    active_only: bool = False,
    search: str | None = None,
):
    statement = select(ScholarshipScheme)

    if active_only:
        statement = statement.where(ScholarshipScheme.is_active.is_(True))

    if search and search.strip():
        statement = statement.where(
            ScholarshipScheme.name.icontains(
                search.strip(),
                autoescape=True,
            )
        )

    return list(
        db.scalars(
            statement.order_by(
                ScholarshipScheme.created_at.desc(),
                ScholarshipScheme.id.desc(),
            )
        ).all()
    )


def update_scheme_status(
    db: Session,
    scheme_id: int,
    data: ScholarshipSchemeStatusUpdate,
):
    with managed_transaction(
        db,
        "Unable to update scholarship scheme",
    ):
        scheme = get_locked_scheme(db, scheme_id)

        scheme.is_active = data.is_active

    db.refresh(scheme)

    return scheme


# ==========================================
# PART 3: APPLICATION QUERY HELPERS
# ==========================================


def application_query():
    return select(ScholarshipApplication).options(
        selectinload(ScholarshipApplication.scheme),
        selectinload(ScholarshipApplication.student),
        selectinload(ScholarshipApplication.allocation),
    )


def get_application(
    db: Session,
    application_id: int,
):
    statement = application_query().where(ScholarshipApplication.id == application_id)

    return get_required_record(
        db.scalar(statement),
        "Scholarship application not found",
    )


def get_locked_application(
    db: Session,
    application_id: int,
):
    statement = (
        select(ScholarshipApplication)
        .where(ScholarshipApplication.id == application_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )

    return get_required_record(
        db.scalar(statement),
        "Scholarship application not found",
    )


def find_existing_application(
    db: Session,
    scheme_id: int,
    allocation_id: int,
):
    return db.scalar(
        select(ScholarshipApplication).where(
            ScholarshipApplication.scheme_id == scheme_id,
            ScholarshipApplication.allocation_id == allocation_id,
        )
    )


def get_locked_allocation(
    db: Session,
    allocation_id: int,
):
    statement = (
        select(StudentFeeAllocation)
        .where(StudentFeeAllocation.id == allocation_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )

    return get_required_record(
        db.scalar(statement),
        "Fee allocation not found",
    )


# ==========================================
# PART 4: CENTRALIZED FINANCIAL VALIDATION
# ==========================================


def calculate_concession_amount(
    total_amount: Decimal,
    concession_type: ConcessionType,
    concession_value: Decimal,
) -> Decimal:
    if total_amount <= ZERO:
        raise ValueError("Total fee amount must be positive")

    if concession_value <= ZERO:
        raise ValueError("Concession value must be positive")

    if concession_type == ConcessionType.FIXED:
        amount = concession_value

    elif concession_type == ConcessionType.PERCENTAGE:
        if concession_value > HUNDRED:
            raise ValueError("Percentage concession cannot exceed 100")

        amount = total_amount * concession_value / HUNDRED

    else:
        raise ValueError("Invalid concession type")

    return amount.quantize(
        MONEY_PRECISION,
        rounding=ROUND_HALF_UP,
    )


def validate_concession(
    allocation: StudentFeeAllocation,
    concession_type: ConcessionType,
    concession_value: Decimal,
    *,
    reviewing: bool = False,
) -> Decimal:
    if allocation.outstanding_amount <= ZERO:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Fee allocation is already settled",
        )

    amount = calculate_concession_amount(
        allocation.total_amount,
        concession_type,
        concession_value,
    )

    if amount <= ZERO:
        raise HTTPException(
            status_code=422,
            detail="Calculated concession amount is too small",
        )

    if amount > allocation.outstanding_amount:
        if reviewing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Concession exceeds current outstanding balance",
            )

        raise HTTPException(
            status_code=422,
            detail="Concession exceeds outstanding fee balance",
        )

    return amount


# ==========================================
# PART 5: SCHOLARSHIP APPLICATION
# ==========================================


def create_application(
    db: Session,
    data: ScholarshipApplicationCreate,
    student_id: int,
):
    with managed_transaction(
        db,
        "Unable to submit scholarship application",
    ):
        allocation = get_locked_allocation(
            db,
            data.allocation_id,
        )

        if allocation.student_id != student_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Fee allocation not found",
            )

        scheme = get_locked_scheme(
            db,
            data.scheme_id,
        )

        if not scheme.is_active:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Scholarship scheme is inactive",
            )

        existing = find_existing_application(
            db,
            scheme.id,
            allocation.id,
        )

        if existing is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Scholarship application already exists",
            )

        validate_concession(
            allocation,
            scheme.concession_type,
            scheme.concession_value,
        )

        application = ScholarshipApplication(
            scheme_id=scheme.id,
            student_id=student_id,
            allocation_id=allocation.id,
            reason=data.reason,
            status=ScholarshipStatus.PENDING,
            concession_type=scheme.concession_type,
            concession_value=scheme.concession_value,
            approved_amount=ZERO,
        )

        db.add(application)
        db.flush()

        application_id = application.id

    return get_application(
        db,
        application_id,
    )


# ==========================================
# PART 6: SEPARATE REVIEW OPERATIONS
# ==========================================


def approve_application(
    db: Session,
    application: ScholarshipApplication,
):
    allocation = get_locked_allocation(
        db,
        application.allocation_id,
    )

    if allocation.student_id != application.student_id:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Invalid application allocation",
        )

    amount = validate_concession(
        allocation,
        application.concession_type,
        application.concession_value,
        reviewing=True,
    )

    allocation.concession_amount += amount

    allocation.status = calculate_allocation_status(
        allocation.total_amount,
        allocation.paid_amount,
        allocation.concession_amount,
    )

    application.approved_amount = amount

    application.status = ScholarshipStatus.APPROVED


def reject_application(
    application: ScholarshipApplication,
    remarks: str | None,
):
    if not remarks or not remarks.strip():
        raise HTTPException(
            status_code=422,
            detail="Rejection remarks are required",
        )

    application.status = ScholarshipStatus.REJECTED

    application.approved_amount = ZERO


def review_application(
    db: Session,
    application_id: int,
    data: ScholarshipReview,
    reviewed_by: int,
):
    with managed_transaction(
        db,
        "Unable to review scholarship application",
    ):
        application = get_locked_application(
            db,
            application_id,
        )

        if application.status != ScholarshipStatus.PENDING:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Application has already been reviewed",
            )

        if data.status == ScholarshipStatus.APPROVED:
            approve_application(
                db,
                application,
            )

        elif data.status == ScholarshipStatus.REJECTED:
            reject_application(
                application,
                data.remarks,
            )

        else:
            raise HTTPException(
                status_code=422,
                detail="Invalid review status",
            )

        application.review_remarks = data.remarks

        application.reviewed_by = reviewed_by

        application.reviewed_at = datetime.now(UTC)

        db.flush()

    return get_application(
        db,
        application_id,
    )


# ==========================================
# PART 7: APPLICATION LIST AND AUTHORIZATION
# ==========================================


def list_applications(
    db: Session,
    student_id: int | None = None,
    scheme_id: int | None = None,
    allocation_id: int | None = None,
    application_status: ScholarshipStatus | None = None,
):
    statement = application_query()

    filters = (
        (ScholarshipApplication.student_id, student_id),
        (ScholarshipApplication.scheme_id, scheme_id),
        (ScholarshipApplication.allocation_id, allocation_id),
        (ScholarshipApplication.status, application_status),
    )

    for column, value in filters:
        if value is not None:
            statement = statement.where(column == value)

    return list(
        db.scalars(
            statement.order_by(
                ScholarshipApplication.applied_at.desc(),
                ScholarshipApplication.id.desc(),
            )
        ).all()
    )


def list_student_applications(
    db: Session,
    student_id: int,
):
    return list_applications(
        db,
        student_id=student_id,
    )


def get_authorized_application(
    db: Session,
    application_id: int,
    current_user: User,
):
    if current_user.role not in VIEWER_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied",
        )

    application = get_application(
        db,
        application_id,
    )

    if (
        current_user.role == UserRole.STUDENT
        and application.student_id != current_user.id
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scholarship application not found",
        )

    return application


# ==========================================
# PART 8: OPTIMIZED DASHBOARD SUMMARY
# ==========================================


def get_scholarship_summary(
    db: Session,
):
    scheme_statement = select(
        func.count(ScholarshipScheme.id).label("total_schemes"),
        func.count(ScholarshipScheme.id)
        .filter(ScholarshipScheme.is_active.is_(True))
        .label("active_schemes"),
    )

    scheme_summary = db.execute(scheme_statement).mappings().one()

    application_statement = select(
        func.count(ScholarshipApplication.id).label("total_applications"),
        func.count(ScholarshipApplication.id)
        .filter(ScholarshipApplication.status == ScholarshipStatus.PENDING)
        .label("pending_applications"),
        func.count(ScholarshipApplication.id)
        .filter(ScholarshipApplication.status == ScholarshipStatus.APPROVED)
        .label("approved_applications"),
        func.count(ScholarshipApplication.id)
        .filter(ScholarshipApplication.status == ScholarshipStatus.REJECTED)
        .label("rejected_applications"),
        func.coalesce(
            func.sum(ScholarshipApplication.approved_amount).filter(
                ScholarshipApplication.status == ScholarshipStatus.APPROVED
            ),
            ZERO,
        ).label("total_concession_amount"),
    )

    application_summary = db.execute(application_statement).mappings().one()

    return {
        **dict(scheme_summary),
        **dict(application_summary),
    }
