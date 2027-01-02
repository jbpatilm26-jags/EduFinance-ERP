from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    Path,
    Query,
    status,
)
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.services.auth.dependencies import (
    require_roles,
)
from app.services.auth.models import User, UserRole
from app.services.payments import service
from app.services.payments.models import (
    PaymentMethod,
    PaymentStatus,
)
from app.services.payments.schemas import (
    PaymentCreate,
    PaymentDetailResponse,
    PaymentResponse,
    PaymentSummaryResponse,
)

router = APIRouter(
    prefix="/api/payments",
    tags=["Payment Management"],
)


PaymentDB = Annotated[
    Session,
    Depends(get_db),
]

PaymentStaff = Annotated[
    User,
    Depends(
        require_roles(
            UserRole.ADMIN,
            UserRole.ACCOUNTANT,
        )
    ),
]

PaymentStudent = Annotated[
    User,
    Depends(require_roles(UserRole.STUDENT)),
]

PaymentViewer = Annotated[
    User,
    Depends(
        require_roles(
            UserRole.ADMIN,
            UserRole.ACCOUNTANT,
            UserRole.STUDENT,
        )
    ),
]


# --------------------------------------------------
# Make payment
# --------------------------------------------------


@router.post(
    "",
    response_model=PaymentResponse,
    status_code=status.HTTP_201_CREATED,
)
def make_payment(
    data: PaymentCreate,
    db: PaymentDB,
    current_user: PaymentStudent,
):
    return service.create_payment(
        db=db,
        data=data,
        student_id=current_user.id,
    )


# --------------------------------------------------
# All payments - staff only
# --------------------------------------------------


@router.get(
    "",
    response_model=list[PaymentDetailResponse],
)
def get_payments(
    db: PaymentDB,
    current_user: PaymentStaff,
    student_id: Annotated[
        int | None,
        Query(gt=0),
    ] = None,
    allocation_id: Annotated[
        int | None,
        Query(gt=0),
    ] = None,
    payment_status: PaymentStatus | None = None,
    payment_method: PaymentMethod | None = None,
    search: Annotated[
        str | None,
        Query(max_length=100),
    ] = None,
):
    return service.list_payments(
        db=db,
        student_id=student_id,
        allocation_id=allocation_id,
        payment_status=payment_status,
        payment_method=payment_method,
        search=search,
    )


# --------------------------------------------------
# Student payment history
# --------------------------------------------------


@router.get(
    "/my-payments",
    response_model=list[PaymentResponse],
)
def get_my_payments(
    db: PaymentDB,
    current_user: PaymentStudent,
):
    return service.list_student_payments(
        db=db,
        student_id=current_user.id,
    )


# --------------------------------------------------
# Financial summary - staff only
# --------------------------------------------------


@router.get(
    "/summary",
    response_model=PaymentSummaryResponse,
)
def payment_summary(
    db: PaymentDB,
    current_user: PaymentStaff,
):
    return service.get_payment_summary(db)


# --------------------------------------------------
# Individual transaction details
# --------------------------------------------------


@router.get(
    "/{payment_id}",
    response_model=PaymentDetailResponse,
)
def payment_details(
    payment_id: Annotated[int, Path(gt=0)],
    db: PaymentDB,
    current_user: PaymentViewer,
):
    return service.get_authorized_payment(
        db=db,
        payment_id=payment_id,
        current_user=current_user,
    )
