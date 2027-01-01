from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    Path,
    Query,
    Response,
    status,
)
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.services.auth.dependencies import (
    require_roles,
)
from app.services.auth.models import User, UserRole
from app.services.fees import service
from app.services.fees.models import FeeAllocationStatus, FeeStructureStatus
from app.services.fees.schemas import (
    AllocationStudentResponse,
    FeeCategoryCreate,
    FeeCategoryResponse,
    FeeCategoryUpdate,
    FeeStructureCreate,
    FeeStructureItemCreate,
    FeeStructureItemResponse,
    FeeStructureItemUpdate,
    FeeStructureResponse,
    FeeStructureSummaryResponse,
    FeeStructureUpdate,
    StudentFeeAllocationCreate,
    StudentFeeAllocationDetailResponse,
    StudentFeeAllocationResponse,
)

# ==========================================
# ROUTER CONFIGURATION
# ==========================================


router = APIRouter(
    prefix="/api/fees",
    tags=["Fee Management"],
)


# ==========================================
# DEPENDENCY CONFIGURATION
# ==========================================


DatabaseSession = Annotated[
    Session,
    Depends(get_db),
]

CategoryID = Annotated[int, Path(gt=0)]

StructureID = Annotated[int, Path(gt=0)]

ItemID = Annotated[int, Path(gt=0)]

CategorySearch = Annotated[
    str | None,
    Query(max_length=100),
]

StructureSearch = Annotated[
    str | None,
    Query(max_length=150),
]

AcademicYearFilter = Annotated[
    str | None,
    Query(pattern=r"^[0-9]{4}-[0-9]{4}$"),
]

ProgramFilter = Annotated[
    str | None,
    Query(max_length=100),
]

SemesterFilter = Annotated[
    int | None,
    Query(ge=1, le=12),
]

staff_only = require_roles(
    UserRole.ADMIN,
    UserRole.ACCOUNTANT,
)

StaffUser = Annotated[
    User,
    Depends(staff_only),
]
AllocationDB = Annotated[
    Session,
    Depends(get_db),
]

AllocationStaff = Annotated[
    User,
    Depends(
        require_roles(
            UserRole.ADMIN,
            UserRole.ACCOUNTANT,
        )
    ),
]

AllocationStudent = Annotated[
    User,
    Depends(require_roles(UserRole.STUDENT)),
]

# ==========================================
# PART 1: FEE CATEGORY MANAGEMENT
# ==========================================


@router.post(
    "/categories",
    response_model=FeeCategoryResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(staff_only)],
)
def create_fee_category(
    data: FeeCategoryCreate,
    db: DatabaseSession,
):
    return service.create_category(
        db=db,
        data=data,
    )


@router.get(
    "/categories",
    response_model=list[FeeCategoryResponse],
    dependencies=[Depends(staff_only)],
)
def list_fee_categories(
    db: DatabaseSession,
    active_only: bool = False,
    search: CategorySearch = None,
):
    return service.list_categories(
        db=db,
        active_only=active_only,
        search=search,
    )


@router.get(
    "/categories/{category_id}",
    response_model=FeeCategoryResponse,
    dependencies=[Depends(staff_only)],
)
def get_fee_category(
    category_id: CategoryID,
    db: DatabaseSession,
):
    return service.get_category(
        db=db,
        category_id=category_id,
    )


@router.patch(
    "/categories/{category_id}",
    response_model=FeeCategoryResponse,
    dependencies=[Depends(staff_only)],
)
def update_fee_category(
    data: FeeCategoryUpdate,
    category_id: CategoryID,
    db: DatabaseSession,
):
    return service.update_category(
        db=db,
        category_id=category_id,
        data=data,
    )


# ==========================================
# PART 2: CREATE FEE STRUCTURE
# ==========================================


@router.post(
    "/structures",
    response_model=FeeStructureResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_fee_structure(
    data: FeeStructureCreate,
    db: DatabaseSession,
    current_user: StaffUser,
):
    return service.create_structure(
        db=db,
        data=data,
        created_by=current_user.id,
    )


# ==========================================
# PART 3: LIST FEE STRUCTURES
# ==========================================


@router.get(
    "/structures",
    response_model=list[FeeStructureSummaryResponse],
    dependencies=[Depends(staff_only)],
)
def list_fee_structures(
    db: DatabaseSession,
    academic_year: AcademicYearFilter = None,
    program: ProgramFilter = None,
    semester: SemesterFilter = None,
    structure_status: FeeStructureStatus | None = None,
    search: StructureSearch = None,
):
    return service.list_structures(
        db=db,
        academic_year=academic_year,
        program=program,
        semester=semester,
        structure_status=structure_status,
        search=search,
    )


# ==========================================
# PART 4: GET FEE STRUCTURE DETAILS
# ==========================================


@router.get(
    "/structures/{structure_id}",
    response_model=FeeStructureResponse,
    dependencies=[Depends(staff_only)],
)
def get_fee_structure(
    structure_id: StructureID,
    db: DatabaseSession,
):
    return service.get_structure(
        db=db,
        structure_id=structure_id,
    )


# ==========================================
# PART 5: UPDATE FEE STRUCTURE
# ==========================================


@router.patch(
    "/structures/{structure_id}",
    response_model=FeeStructureResponse,
    dependencies=[Depends(staff_only)],
)
def update_fee_structure(
    structure_id: StructureID,
    data: FeeStructureUpdate,
    db: DatabaseSession,
):
    return service.update_structure(
        db=db,
        structure_id=structure_id,
        data=data,
    )


# ==========================================
# PART 6: ADD FEE COMPONENT
# ==========================================


@router.post(
    "/structures/{structure_id}/items",
    response_model=FeeStructureItemResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(staff_only)],
)
def add_fee_structure_item(
    structure_id: StructureID,
    data: FeeStructureItemCreate,
    db: DatabaseSession,
):
    return service.add_structure_item(
        db=db,
        structure_id=structure_id,
        data=data,
    )


# ==========================================
# PART 7: UPDATE FEE COMPONENT
# ==========================================


@router.patch(
    "/structures/{structure_id}/items/{item_id}",
    response_model=FeeStructureItemResponse,
    dependencies=[Depends(staff_only)],
)
def update_fee_structure_item(
    structure_id: StructureID,
    item_id: ItemID,
    data: FeeStructureItemUpdate,
    db: DatabaseSession,
):
    return service.update_structure_item(
        db=db,
        structure_id=structure_id,
        item_id=item_id,
        data=data,
    )


# ==========================================
# PART 8: REMOVE FEE COMPONENT
# ==========================================


@router.delete(
    "/structures/{structure_id}/items/{item_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    dependencies=[Depends(staff_only)],
)
def remove_fee_structure_item(
    structure_id: StructureID,
    item_id: ItemID,
    db: DatabaseSession,
):
    service.remove_structure_item(
        db=db,
        structure_id=structure_id,
        item_id=item_id,
    )

    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ==========================================
# PART 9: ACTIVATE FEE STRUCTURE
# ==========================================


@router.post(
    "/structures/{structure_id}/activate",
    response_model=FeeStructureResponse,
    dependencies=[Depends(staff_only)],
)
def activate_fee_structure(
    structure_id: StructureID,
    db: DatabaseSession,
):
    return service.activate_structure(
        db=db,
        structure_id=structure_id,
    )


# ==========================================
# PART 10: ARCHIVE FEE STRUCTURE
# ==========================================


@router.post(
    "/structures/{structure_id}/archive",
    response_model=FeeStructureResponse,
    dependencies=[Depends(staff_only)],
)
def archive_fee_structure(
    structure_id: StructureID,
    db: DatabaseSession,
):
    return service.archive_structure(
        db=db,
        structure_id=structure_id,
    )


# ==========================================
# STUDENT FEE ALLOCATION ENDPOINTS
# ==========================================


@router.post(
    "/allocations",
    response_model=StudentFeeAllocationDetailResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_student_fee_allocation(
    data: StudentFeeAllocationCreate,
    db: AllocationDB,
    current_user: AllocationStaff,
):

    return service.create_allocation(
        db=db,
        data=data,
        allocated_by=current_user.id,
    )


@router.get(
    "/allocations",
    response_model=list[StudentFeeAllocationDetailResponse],
)
def list_student_fee_allocations(
    db: AllocationDB,
    current_user: AllocationStaff,
    student_id: Annotated[
        int | None,
        Query(gt=0),
    ] = None,
    fee_structure_id: Annotated[
        int | None,
        Query(gt=0),
    ] = None,
    allocation_status: FeeAllocationStatus | None = None,
    overdue_only: bool = False,
):

    return service.list_allocations(
        db=db,
        student_id=student_id,
        fee_structure_id=fee_structure_id,
        allocation_status=allocation_status,
        overdue_only=overdue_only,
    )


@router.get(
    "/allocations/{allocation_id}",
    response_model=StudentFeeAllocationDetailResponse,
)
def get_student_fee_allocation(
    allocation_id: Annotated[
        int,
        Path(gt=0),
    ],
    db: AllocationDB,
    current_user: AllocationStaff,
):

    return service.get_allocation(
        db=db,
        allocation_id=allocation_id,
    )


@router.get(
    "/my-fees",
    response_model=list[StudentFeeAllocationResponse],
)
def get_my_fees(
    db: AllocationDB,
    current_user: AllocationStudent,
):

    return service.list_student_allocations(
        db=db,
        student_id=current_user.id,
    )


@router.get(
    "/students",
    response_model=list[AllocationStudentResponse],
)
def get_eligible_students(
    db: AllocationDB,
    current_user: AllocationStaff,
):
    return service.list_eligible_students(db)
