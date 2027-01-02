from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Path,
    Query,
    status,
)
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.services.auth.dependencies import require_roles
from app.services.auth.models import User, UserRole
from app.services.scholarships import service
from app.services.scholarships.models import ScholarshipStatus
from app.services.scholarships.schemas import (
    ScholarshipApplicationCreate,
    ScholarshipApplicationResponse,
    ScholarshipReview,
    ScholarshipSchemeCreate,
    ScholarshipSchemeResponse,
    ScholarshipSchemeStatusUpdate,
    ScholarshipSummaryResponse,
)

router = APIRouter(
    prefix="/api/scholarships",
    tags=["Scholarship Management"],
)


# ==========================================
# ROLE-BASED DEPENDENCIES
# ==========================================


ScholarshipDB = Annotated[
    Session,
    Depends(get_db),
]

ScholarshipStaff = Annotated[
    User,
    Depends(
        require_roles(
            UserRole.ADMIN,
            UserRole.ACCOUNTANT,
        )
    ),
]

ScholarshipStudent = Annotated[
    User,
    Depends(
        require_roles(
            UserRole.STUDENT,
        )
    ),
]

ScholarshipViewer = Annotated[
    User,
    Depends(
        require_roles(
            UserRole.ADMIN,
            UserRole.ACCOUNTANT,
            UserRole.STUDENT,
        )
    ),
]


# ==========================================
# SCHOLARSHIP SCHEME ENDPOINTS
# ==========================================


@router.post(
    "/schemes",
    response_model=ScholarshipSchemeResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_scholarship_scheme(
    data: ScholarshipSchemeCreate,
    db: ScholarshipDB,
    current_user: ScholarshipStaff,
):
    return service.create_scheme(
        db,
        data,
        created_by=current_user.id,
    )


@router.get(
    "/schemes",
    response_model=list[ScholarshipSchemeResponse],
)
def get_scholarship_schemes(
    db: ScholarshipDB,
    current_user: ScholarshipViewer,
    active_only: bool = False,
    search: Annotated[
        str | None,
        Query(max_length=150),
    ] = None,
):
    if current_user.role == UserRole.STUDENT:
        active_only = True

    return service.list_schemes(
        db,
        active_only=active_only,
        search=search,
    )


@router.get(
    "/schemes/{scheme_id}",
    response_model=ScholarshipSchemeResponse,
)
def get_scholarship_scheme(
    scheme_id: Annotated[int, Path(gt=0)],
    db: ScholarshipDB,
    current_user: ScholarshipViewer,
):
    scheme = service.get_scheme(
        db,
        scheme_id,
    )

    if current_user.role == UserRole.STUDENT and not scheme.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scholarship scheme not found",
        )

    return scheme


@router.patch(
    "/schemes/{scheme_id}/status",
    response_model=ScholarshipSchemeResponse,
)
def change_scholarship_scheme_status(
    scheme_id: Annotated[int, Path(gt=0)],
    data: ScholarshipSchemeStatusUpdate,
    db: ScholarshipDB,
    current_user: ScholarshipStaff,
):
    return service.update_scheme_status(
        db,
        scheme_id,
        data,
    )


# ==========================================
# SCHOLARSHIP APPLICATION ENDPOINTS
# ==========================================


@router.post(
    "/applications",
    response_model=ScholarshipApplicationResponse,
    status_code=status.HTTP_201_CREATED,
)
def submit_scholarship_application(
    data: ScholarshipApplicationCreate,
    db: ScholarshipDB,
    current_user: ScholarshipStudent,
):
    return service.create_application(
        db,
        data,
        student_id=current_user.id,
    )


@router.get(
    "/applications",
    response_model=list[ScholarshipApplicationResponse],
)
def get_scholarship_applications(
    db: ScholarshipDB,
    current_user: ScholarshipStaff,
    student_id: Annotated[
        int | None,
        Query(gt=0),
    ] = None,
    scheme_id: Annotated[
        int | None,
        Query(gt=0),
    ] = None,
    allocation_id: Annotated[
        int | None,
        Query(gt=0),
    ] = None,
    application_status: ScholarshipStatus | None = None,
):
    return service.list_applications(
        db,
        student_id=student_id,
        scheme_id=scheme_id,
        allocation_id=allocation_id,
        application_status=application_status,
    )


@router.get(
    "/my-applications",
    response_model=list[ScholarshipApplicationResponse],
)
def get_my_scholarship_applications(
    db: ScholarshipDB,
    current_user: ScholarshipStudent,
):
    return service.list_student_applications(
        db,
        student_id=current_user.id,
    )


@router.get(
    "/applications/{application_id}",
    response_model=ScholarshipApplicationResponse,
)
def get_scholarship_application(
    application_id: Annotated[int, Path(gt=0)],
    db: ScholarshipDB,
    current_user: ScholarshipViewer,
):
    return service.get_authorized_application(
        db,
        application_id,
        current_user,
    )


@router.post(
    "/applications/{application_id}/review",
    response_model=ScholarshipApplicationResponse,
)
def review_scholarship_application(
    application_id: Annotated[int, Path(gt=0)],
    data: ScholarshipReview,
    db: ScholarshipDB,
    current_user: ScholarshipStaff,
):
    return service.review_application(
        db,
        application_id,
        data,
        reviewed_by=current_user.id,
    )


# ==========================================
# SCHOLARSHIP DASHBOARD
# ==========================================


@router.get(
    "/summary",
    response_model=ScholarshipSummaryResponse,
)
def get_scholarship_dashboard_summary(
    db: ScholarshipDB,
    current_user: ScholarshipStaff,
):
    return service.get_scholarship_summary(db)
