from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    Path,
    Query,
    Response,
)
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.services.auth.dependencies import (
    require_roles,
)
from app.services.auth.models import (
    User,
    UserRole,
)
from app.services.receipts.pdf_generator import (
    generate_receipt_pdf,
)
from app.services.receipts.schemas import (
    ReceiptCreate,
    ReceiptResponse,
    ReceiptSummaryResponse,
)
from app.services.receipts.service import (
    generate_receipt,
    get_authorized_receipt,
    get_receipt_summary,
    list_receipts,
    list_student_receipts,
)

router = APIRouter(
    prefix="/api/receipts",
    tags=["Receipt Management"],
)


ReceiptDB = Annotated[
    Session,
    Depends(get_db),
]


ReceiptStaff = Annotated[
    User,
    Depends(
        require_roles(
            UserRole.ADMIN,
            UserRole.ACCOUNTANT,
        )
    ),
]


ReceiptStudent = Annotated[
    User,
    Depends(
        require_roles(
            UserRole.STUDENT,
        )
    ),
]


ReceiptViewer = Annotated[
    User,
    Depends(
        require_roles(
            UserRole.ADMIN,
            UserRole.ACCOUNTANT,
            UserRole.STUDENT,
        )
    ),
]


@router.post(
    "/generate",
    response_model=ReceiptResponse,
    status_code=200,
)
def generate_receipt_endpoint(
    data: ReceiptCreate,
    db: ReceiptDB,
    current_user: ReceiptViewer,
):
    return generate_receipt(
        db,
        data.payment_id,
        current_user,
    )


@router.get(
    "",
    response_model=list[ReceiptResponse],
)
def list_receipts_endpoint(
    db: ReceiptDB,
    current_user: ReceiptStaff,
    student_id: Annotated[
        int | None,
        Query(gt=0),
    ] = None,
    payment_id: Annotated[
        int | None,
        Query(gt=0),
    ] = None,
    search: Annotated[
        str | None,
        Query(max_length=100),
    ] = None,
):
    return list_receipts(
        db,
        student_id=student_id,
        payment_id=payment_id,
        search=search,
    )


@router.get(
    "/my-receipts",
    response_model=list[ReceiptResponse],
)
def my_receipts_endpoint(
    db: ReceiptDB,
    current_user: ReceiptStudent,
):
    return list_student_receipts(
        db,
        current_user.id,
    )


@router.get(
    "/summary",
    response_model=ReceiptSummaryResponse,
)
def receipt_summary_endpoint(
    db: ReceiptDB,
    current_user: ReceiptStaff,
):
    return get_receipt_summary(db)


@router.get(
    "/{receipt_id}",
    response_model=ReceiptResponse,
)
def receipt_details_endpoint(
    receipt_id: Annotated[
        int,
        Path(gt=0),
    ],
    db: ReceiptDB,
    current_user: ReceiptViewer,
):
    return get_authorized_receipt(
        db,
        receipt_id,
        current_user,
    )


@router.get(
    "/{receipt_id}/download",
    response_class=Response,
    responses={200: {"content": {"application/pdf": {}}}},
)
def download_receipt_endpoint(
    receipt_id: Annotated[
        int,
        Path(gt=0),
    ],
    db: ReceiptDB,
    current_user: ReceiptViewer,
):
    receipt = get_authorized_receipt(
        db,
        receipt_id,
        current_user,
    )

    pdf_content = generate_receipt_pdf(receipt)

    filename = f"{receipt.receipt_number}.pdf"

    return Response(
        content=pdf_content,
        media_type="application/pdf",
        headers={
            "Content-Disposition": (f'attachment; filename="{filename}"'),
            "Cache-Control": "private, no-store",
        },
    )
