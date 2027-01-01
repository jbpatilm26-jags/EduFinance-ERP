from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.services.auth.dependencies import require_roles
from app.services.auth.models import UserRole
from app.services.fees import service
from app.services.fees.schemas import (
    FeeCategoryCreate,
    FeeCategoryResponse,
    FeeCategoryUpdate,
)

# ==========================================
# Router Configuration
# ==========================================

router = APIRouter(
    prefix="/api/fees",
    tags=["Fee Management"],
)


# ==========================================
# Dependency Configuration
# ==========================================

DatabaseSession = Annotated[Session, Depends(get_db)]

CategoryID = Annotated[int, Path(gt=0)]

CategorySearch = Annotated[
    str | None,
    Query(max_length=100),
]

staff_only = require_roles(
    UserRole.ADMIN,
    UserRole.ACCOUNTANT,
)


# ==========================================
# Create Fee Category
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


# ==========================================
# List Fee Categories
# ==========================================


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


# ==========================================
# Get Fee Category by ID
# ==========================================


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


# ==========================================
# Update Fee Category
# ==========================================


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
