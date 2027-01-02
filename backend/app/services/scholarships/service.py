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

STAFF_ROLES = {
    UserRole.ADMIN,
    UserRole.ACCOUNTANT,
}


# ==========================================
# PART 1: SCHOLARSHIP SCHEME MANAGEMENT
# ==========================================


def find_scheme_by_name(
    db: Session,
    name: str,
):
    statement = select(ScholarshipScheme).where(
        func.lower(ScholarshipScheme.name) == func.lower(name)
    )

    return db.scalar(statement)


def create_scheme(
    db: Session,
    data: ScholarshipSchemeCreate,
    created_by: int,
):
    existing = find_scheme_by_name(
        db,
        data.name,
    )

    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Scholarship scheme already exists",
        )

    scheme = ScholarshipScheme(
        name=data.name,
        description=data.description,
        concession_type=data.concession_type,
        concession_value=data.concession_value,
        is_active=True,
        created_by=created_by,
    )

    db.add(scheme)

    try:
        db.commit()
        db.refresh(scheme)

    except IntegrityError as exc:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Unable to create scholarship scheme",
        ) from exc

    return scheme


def get_scheme(
    db: Session,
    scheme_id: int,
):
    scheme = db.get(
        ScholarshipScheme,
        scheme_id,
    )

    if scheme is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scholarship scheme not found",
        )

    return scheme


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

    statement = statement.order_by(
        ScholarshipScheme.created_at.desc(),
        ScholarshipScheme.id.desc(),
    )

    return list(db.scalars(statement).all())


def update_scheme_status(
    db: Session,
    scheme_id: int,
    data: ScholarshipSchemeStatusUpdate,
):
    scheme = get_scheme(
        db,
        scheme_id,
    )

    scheme.is_active = data.is_active

    try:
        db.commit()
        db.refresh(scheme)

    except IntegrityError as exc:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Unable to update scholarship scheme",
        ) from exc

    return scheme


# ==========================================
# PART 2: APPLICATION HELPER FUNCTIONS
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

    application = db.scalar(statement)

    if application is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scholarship application not found",
        )

    return application


def find_existing_application(
    db: Session,
    scheme_id: int,
    allocation_id: int,
):
    statement = select(ScholarshipApplication).where(
        ScholarshipApplication.scheme_id == scheme_id,
        ScholarshipApplication.allocation_id == allocation_id,
    )

    return db.scalar(statement)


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

    allocation = db.scalar(statement)

    if allocation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Fee allocation not found",
        )

    return allocation


# ==========================================
# PART 3: CONCESSION CALCULATION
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
        Decimal("0.01"),
        rounding=ROUND_HALF_UP,
    )


# ==========================================
# PART 4: STUDENT SCHOLARSHIP APPLICATION
# ==========================================


def create_application(
    db: Session,
    data: ScholarshipApplicationCreate,
    student_id: int,
):
    try:
        allocation = get_locked_allocation(
            db,
            data.allocation_id,
        )

        if allocation.student_id != student_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Fee allocation not found",
            )

        scheme = db.scalar(
            select(ScholarshipScheme)
            .where(ScholarshipScheme.id == data.scheme_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )

        if scheme is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Scholarship scheme not found",
            )

        if not scheme.is_active:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Scholarship scheme is inactive",
            )

        existing = find_existing_application(
            db,
            data.scheme_id,
            data.allocation_id,
        )

        if existing is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Scholarship application already exists",
            )

        if allocation.outstanding_amount <= ZERO:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Fee allocation is already settled",
            )

        estimated_amount = calculate_concession_amount(
            allocation.total_amount,
            scheme.concession_type,
            scheme.concession_value,
        )

        if estimated_amount <= ZERO:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Calculated concession amount is too small",
            )

        if estimated_amount > allocation.outstanding_amount:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Concession exceeds outstanding fee balance",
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

        db.commit()

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError as exc:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Unable to submit scholarship application",
        ) from exc

    except Exception:
        db.rollback()
        raise

    return get_application(
        db,
        application_id,
    )


# ==========================================
# PART 5: REVIEW SCHOLARSHIP APPLICATION
# ==========================================


def review_application(
    db: Session,
    application_id: int,
    data: ScholarshipReview,
    reviewed_by: int,
):
    try:
        statement = (
            select(ScholarshipApplication)
            .where(ScholarshipApplication.id == application_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )

        application = db.scalar(statement)

        if application is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Scholarship application not found",
            )

        if application.status != ScholarshipStatus.PENDING:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Application has already been reviewed",
            )

        if data.status == ScholarshipStatus.APPROVED:
            allocation = get_locked_allocation(
                db,
                application.allocation_id,
            )

            if allocation.student_id != application.student_id:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Invalid application allocation",
                )

            if allocation.outstanding_amount <= ZERO:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Fee allocation is already settled",
                )

            concession_amount = calculate_concession_amount(
                allocation.total_amount,
                application.concession_type,
                application.concession_value,
            )

            if concession_amount <= ZERO:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    detail="Calculated concession amount is too small",
                )

            if concession_amount > allocation.outstanding_amount:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Concession exceeds current outstanding balance",
                )

            allocation.concession_amount += concession_amount

            allocation.status = calculate_allocation_status(
                allocation.total_amount,
                allocation.paid_amount,
                allocation.concession_amount,
            )

            application.approved_amount = concession_amount

            application.status = ScholarshipStatus.APPROVED

        elif data.status == ScholarshipStatus.REJECTED:
            if not data.remarks or not data.remarks.strip():
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    detail="Rejection remarks are required",
                )

            application.status = ScholarshipStatus.REJECTED

            application.approved_amount = ZERO

        else:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Invalid review status",
            )

        application.review_remarks = data.remarks

        application.reviewed_by = reviewed_by

        application.reviewed_at = datetime.now(UTC)

        db.flush()
        db.commit()

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError as exc:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Unable to review scholarship application",
        ) from exc

    except Exception:
        db.rollback()
        raise

    return get_application(
        db,
        application_id,
    )


# ==========================================
# PART 6: APPLICATION LIST AND FILTERS
# ==========================================


def list_applications(
    db: Session,
    student_id: int | None = None,
    scheme_id: int | None = None,
    allocation_id: int | None = None,
    application_status: ScholarshipStatus | None = None,
):
    statement = application_query()

    if student_id is not None:
        statement = statement.where(ScholarshipApplication.student_id == student_id)

    if scheme_id is not None:
        statement = statement.where(ScholarshipApplication.scheme_id == scheme_id)

    if allocation_id is not None:
        statement = statement.where(
            ScholarshipApplication.allocation_id == allocation_id
        )

    if application_status is not None:
        statement = statement.where(ScholarshipApplication.status == application_status)

    statement = statement.order_by(
        ScholarshipApplication.applied_at.desc(),
        ScholarshipApplication.id.desc(),
    )

    return list(db.scalars(statement).all())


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
    if current_user.role not in STAFF_ROLES and current_user.role != UserRole.STUDENT:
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
# PART 7: SCHOLARSHIP DASHBOARD SUMMARY
# ==========================================


def get_scholarship_summary(
    db: Session,
):
    total_schemes = db.scalar(select(func.count(ScholarshipScheme.id))) or 0

    active_schemes = (
        db.scalar(
            select(func.count(ScholarshipScheme.id)).where(
                ScholarshipScheme.is_active.is_(True)
            )
        )
        or 0
    )

    total_applications = db.scalar(select(func.count(ScholarshipApplication.id))) or 0

    pending_applications = (
        db.scalar(
            select(func.count(ScholarshipApplication.id)).where(
                ScholarshipApplication.status == ScholarshipStatus.PENDING
            )
        )
        or 0
    )

    approved_applications = (
        db.scalar(
            select(func.count(ScholarshipApplication.id)).where(
                ScholarshipApplication.status == ScholarshipStatus.APPROVED
            )
        )
        or 0
    )

    rejected_applications = (
        db.scalar(
            select(func.count(ScholarshipApplication.id)).where(
                ScholarshipApplication.status == ScholarshipStatus.REJECTED
            )
        )
        or 0
    )

    total_concession_amount = db.scalar(
        select(
            func.coalesce(
                func.sum(ScholarshipApplication.approved_amount),
                ZERO,
            )
        ).where(ScholarshipApplication.status == ScholarshipStatus.APPROVED)
    )

    return {
        "total_schemes": total_schemes,
        "active_schemes": active_schemes,
        "total_applications": total_applications,
        "pending_applications": pending_applications,
        "approved_applications": approved_applications,
        "rejected_applications": rejected_applications,
        "total_concession_amount": total_concession_amount,
    }
