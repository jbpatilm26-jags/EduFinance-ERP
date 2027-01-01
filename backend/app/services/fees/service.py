from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.services.fees.models import FeeCategory
from app.services.fees.schemas import (
    FeeCategoryCreate,
    FeeCategoryUpdate,
)

# ==========================================================
# FIND CATEGORY BY NAME
# ==========================================================


def find_category_by_name(
    db: Session,
    name: str,
    exclude_id: int | None = None,
) -> FeeCategory | None:

    statement = select(FeeCategory).where(
        func.lower(FeeCategory.name) == func.lower(name)
    )

    if exclude_id is not None:
        statement = statement.where(FeeCategory.id != exclude_id)

    return db.scalar(statement)


# ==========================================================
# CREATE CATEGORY
# ==========================================================


def create_category(
    db: Session,
    data: FeeCategoryCreate,
) -> FeeCategory:

    existing_category = find_category_by_name(
        db,
        data.name,
    )

    if existing_category:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Fee category already exists",
        )

    category = FeeCategory(
        name=data.name,
        description=data.description,
        is_active=True,
    )

    db.add(category)

    try:
        db.commit()
        db.refresh(category)

    except IntegrityError as exc:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Fee category conflicts with an existing record",
        ) from exc

    return category


# ==========================================================
# LIST CATEGORIES
# ==========================================================


def list_categories(
    db: Session,
    active_only: bool = False,
    search: str | None = None,
) -> list[FeeCategory]:

    statement = select(FeeCategory)

    if active_only:
        statement = statement.where(FeeCategory.is_active.is_(True))

    if search and search.strip():
        statement = statement.where(
            FeeCategory.name.icontains(
                search.strip(),
                autoescape=True,
            )
        )

    statement = statement.order_by(FeeCategory.name)

    return list(db.scalars(statement).all())


# ==========================================================
# GET CATEGORY BY ID
# ==========================================================


def get_category(
    db: Session,
    category_id: int,
) -> FeeCategory:

    category = db.get(
        FeeCategory,
        category_id,
    )

    if category is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Fee category not found",
        )

    return category


# ==========================================================
# UPDATE CATEGORY
# ==========================================================


def update_category(
    db: Session,
    category_id: int,
    data: FeeCategoryUpdate,
) -> FeeCategory:

    category = get_category(
        db,
        category_id,
    )

    changes = data.model_dump(exclude_unset=True)

    if "name" in changes:
        existing_category = find_category_by_name(
            db,
            changes["name"],
            exclude_id=category_id,
        )

        if existing_category:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Fee category name already exists",
            )

    for field, value in changes.items():
        setattr(category, field, value)

    try:
        db.commit()
        db.refresh(category)

    except IntegrityError as exc:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Fee category update conflicts with an existing record",
        ) from exc

    return category
