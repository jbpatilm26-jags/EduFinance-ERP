from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.services.fees.models import (
    FeeCategory,
    FeeStructure,
    FeeStructureItem,
    FeeStructureStatus,
)
from app.services.fees.schemas import (
    FeeCategoryCreate,
    FeeCategoryUpdate,
    FeeStructureCreate,
    FeeStructureItemCreate,
    FeeStructureItemUpdate,
    FeeStructureUpdate,
)

MAX_FEE_TOTAL = Decimal("9999999999.99")


# ==========================================
# PART 1: FEE CATEGORY MANAGEMENT
# ==========================================


def find_category_by_name(
    db: Session,
    name: str,
    exclude_id: int | None = None,
):

    statement = select(FeeCategory).where(
        func.lower(FeeCategory.name) == func.lower(name)
    )

    if exclude_id is not None:
        statement = statement.where(FeeCategory.id != exclude_id)

    return db.scalar(statement)


def create_category(
    db: Session,
    data: FeeCategoryCreate,
):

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
            detail="Fee category already exists",
        ) from exc

    return category


def list_categories(
    db: Session,
    active_only: bool = False,
    search: str | None = None,
):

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


def get_category(
    db: Session,
    category_id: int,
):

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


def update_category(
    db: Session,
    category_id: int,
    data: FeeCategoryUpdate,
):

    category = get_category(
        db,
        category_id,
    )

    update_data = data.model_dump(exclude_unset=True)

    if "name" in update_data:
        existing_category = find_category_by_name(
            db,
            update_data["name"],
            exclude_id=category_id,
        )

        if existing_category:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Fee category already exists",
            )

    for field, value in update_data.items():
        setattr(category, field, value)

    try:
        db.commit()
        db.refresh(category)

    except IntegrityError as exc:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Fee category already exists",
        ) from exc

    return category


# ==========================================
# PART 2: FEE STRUCTURE HELPER FUNCTIONS
# ==========================================


def get_structure(
    db: Session,
    structure_id: int,
    for_update: bool = False,
):

    statement = (
        select(FeeStructure)
        .where(FeeStructure.id == structure_id)
        .options(
            selectinload(FeeStructure.items).selectinload(FeeStructureItem.category)
        )
        .execution_options(populate_existing=True)
    )

    if for_update:
        statement = statement.with_for_update()

    structure = db.scalar(statement)

    if structure is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Fee structure not found",
        )

    return structure


def ensure_draft(
    structure: FeeStructure,
):

    if structure.status != FeeStructureStatus.DRAFT:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Only draft fee structures can be modified",
        )


def find_duplicate_structure(
    db: Session,
    name: str,
    academic_year: str,
    program: str,
    semester: int,
    exclude_id: int | None = None,
):

    statement = select(FeeStructure).where(
        FeeStructure.name == name,
        FeeStructure.academic_year == academic_year,
        FeeStructure.program == program,
        FeeStructure.semester == semester,
    )

    if exclude_id is not None:
        statement = statement.where(FeeStructure.id != exclude_id)

    return db.scalar(statement)


def get_structure_item(
    db: Session,
    structure_id: int,
    item_id: int,
):

    statement = (
        select(FeeStructureItem)
        .where(
            FeeStructureItem.id == item_id,
            FeeStructureItem.fee_structure_id == structure_id,
        )
        .options(selectinload(FeeStructureItem.category))
    )

    item = db.scalar(statement)

    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Fee structure item not found",
        )

    return item


def validate_total_amount(
    total: Decimal,
):

    if total > MAX_FEE_TOTAL:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Total fee amount exceeds allowed limit",
        )


def get_active_category_for_update(
    db: Session,
    category_id: int,
):

    statement = (
        select(FeeCategory)
        .where(FeeCategory.id == category_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )

    category = db.scalar(statement)

    if category is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Fee category not found",
        )

    if not category.is_active:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Fee category is inactive",
        )

    return category


# ==========================================
# PART 3: CREATE FEE STRUCTURE
# ==========================================


def create_structure(
    db: Session,
    data: FeeStructureCreate,
    created_by: int,
):

    existing_structure = find_duplicate_structure(
        db=db,
        name=data.name,
        academic_year=data.academic_year,
        program=data.program,
        semester=data.semester,
    )

    if existing_structure:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Fee structure already exists",
        )

    structure = FeeStructure(
        name=data.name,
        academic_year=data.academic_year,
        program=data.program,
        semester=data.semester,
        status=FeeStructureStatus.DRAFT,
        created_by=created_by,
    )

    db.add(structure)

    try:
        db.flush()
        structure_id = structure.id
        db.commit()

    except IntegrityError as exc:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Unable to create fee structure",
        ) from exc

    return get_structure(
        db,
        structure_id,
    )


# ==========================================
# PART 4: LIST AND FILTER FEE STRUCTURES
# ==========================================


def list_structures(
    db: Session,
    academic_year: str | None = None,
    program: str | None = None,
    semester: int | None = None,
    structure_status: FeeStructureStatus | None = None,
    search: str | None = None,
):

    statement = select(FeeStructure).options(selectinload(FeeStructure.items))

    if academic_year:
        statement = statement.where(FeeStructure.academic_year == academic_year)

    if program and program.strip():
        statement = statement.where(
            FeeStructure.program.icontains(
                program.strip(),
                autoescape=True,
            )
        )

    if semester is not None:
        statement = statement.where(FeeStructure.semester == semester)

    if structure_status is not None:
        statement = statement.where(FeeStructure.status == structure_status)

    if search and search.strip():
        statement = statement.where(
            FeeStructure.name.icontains(
                search.strip(),
                autoescape=True,
            )
        )

    statement = statement.order_by(
        FeeStructure.created_at.desc(),
        FeeStructure.id.desc(),
    )

    return list(db.scalars(statement).all())


# ==========================================
# PART 5: UPDATE FEE STRUCTURE
# ==========================================


def update_structure(
    db: Session,
    structure_id: int,
    data: FeeStructureUpdate,
):

    structure = get_structure(
        db,
        structure_id,
        for_update=True,
    )

    ensure_draft(structure)

    update_data = data.model_dump(exclude_unset=True)

    existing_structure = find_duplicate_structure(
        db=db,
        name=update_data.get(
            "name",
            structure.name,
        ),
        academic_year=update_data.get(
            "academic_year",
            structure.academic_year,
        ),
        program=update_data.get(
            "program",
            structure.program,
        ),
        semester=update_data.get(
            "semester",
            structure.semester,
        ),
        exclude_id=structure_id,
    )

    if existing_structure:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Fee structure already exists",
        )

    for field, value in update_data.items():
        setattr(structure, field, value)

    try:
        db.commit()

    except IntegrityError as exc:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Unable to update fee structure",
        ) from exc

    return get_structure(
        db,
        structure_id,
    )


# ==========================================
# PART 6: ADD FEE COMPONENT
# ==========================================


def add_structure_item(
    db: Session,
    structure_id: int,
    data: FeeStructureItemCreate,
):

    structure = get_structure(
        db,
        structure_id,
        for_update=True,
    )

    ensure_draft(structure)

    get_active_category_for_update(
        db,
        data.fee_category_id,
    )

    existing_item = db.scalar(
        select(FeeStructureItem).where(
            FeeStructureItem.fee_structure_id == structure_id,
            FeeStructureItem.fee_category_id == data.fee_category_id,
        )
    )

    if existing_item:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Fee category already exists in this structure",
        )

    new_total = structure.total_amount + data.amount

    validate_total_amount(new_total)

    item = FeeStructureItem(
        fee_structure_id=structure_id,
        fee_category_id=data.fee_category_id,
        amount=data.amount,
    )

    db.add(item)

    try:
        db.flush()
        item_id = item.id
        db.commit()

    except IntegrityError as exc:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Unable to add fee component",
        ) from exc

    return get_structure_item(
        db,
        structure_id,
        item_id,
    )


# ==========================================
# PART 7: UPDATE FEE COMPONENT
# ==========================================


def update_structure_item(
    db: Session,
    structure_id: int,
    item_id: int,
    data: FeeStructureItemUpdate,
):

    structure = get_structure(
        db,
        structure_id,
        for_update=True,
    )

    ensure_draft(structure)

    item = get_structure_item(
        db,
        structure_id,
        item_id,
    )

    get_active_category_for_update(
        db,
        item.fee_category_id,
    )

    new_total = structure.total_amount - item.amount + data.amount

    validate_total_amount(new_total)

    item.amount = data.amount

    try:
        db.commit()

    except IntegrityError as exc:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Unable to update fee component",
        ) from exc

    return get_structure_item(
        db,
        structure_id,
        item_id,
    )


# ==========================================
# PART 8: REMOVE FEE COMPONENT
# ==========================================


def remove_structure_item(
    db: Session,
    structure_id: int,
    item_id: int,
):

    structure = get_structure(
        db,
        structure_id,
        for_update=True,
    )

    ensure_draft(structure)

    item = get_structure_item(
        db,
        structure_id,
        item_id,
    )

    try:
        db.delete(item)
        db.commit()

    except IntegrityError as exc:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Unable to remove fee component",
        ) from exc


# ==========================================
# PART 9: ACTIVATE FEE STRUCTURE
# ==========================================


def activate_structure(
    db: Session,
    structure_id: int,
):

    structure = get_structure(
        db,
        structure_id,
        for_update=True,
    )

    ensure_draft(structure)

    if not structure.items:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot activate an empty fee structure",
        )

    category_ids = sorted({item.fee_category_id for item in structure.items})

    for category_id in category_ids:
        get_active_category_for_update(
            db,
            category_id,
        )

    if structure.total_amount <= Decimal("0.00"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Total fee amount must be greater than zero",
        )

    validate_total_amount(structure.total_amount)

    structure.status = FeeStructureStatus.ACTIVE

    try:
        db.commit()

    except IntegrityError as exc:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Unable to activate fee structure",
        ) from exc

    return get_structure(
        db,
        structure_id,
    )


# ==========================================
# PART 10: ARCHIVE FEE STRUCTURE
# ==========================================


def archive_structure(
    db: Session,
    structure_id: int,
):

    structure = get_structure(
        db,
        structure_id,
        for_update=True,
    )

    if structure.status != FeeStructureStatus.ACTIVE:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Only active fee structures can be archived",
        )

    structure.status = FeeStructureStatus.ARCHIVED

    try:
        db.commit()

    except IntegrityError as exc:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Unable to archive fee structure",
        ) from exc

    return get_structure(
        db,
        structure_id,
    )
