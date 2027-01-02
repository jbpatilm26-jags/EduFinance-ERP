from datetime import date, datetime
from decimal import Decimal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

from app.services.fees.models import (
    FeeAllocationStatus,
    FeeStructureStatus,
)

# ==========================================
# FEE CATEGORY SCHEMAS
# ==========================================


class FeeCategoryCreate(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    name: str = Field(min_length=2, max_length=100)

    description: str | None = Field(
        default=None,
        max_length=500,
    )

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        value = " ".join(value.split())

        if len(value) < 2:
            raise ValueError("Category name must contain at least 2 characters")

        return value


class FeeCategoryUpdate(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    name: str | None = Field(
        default=None,
        min_length=2,
        max_length=100,
    )

    description: str | None = Field(
        default=None,
        max_length=500,
    )

    is_active: bool | None = None

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str | None) -> str | None:

        if value is None:
            return None

        value = " ".join(value.split())

        if len(value) < 2:
            raise ValueError("Category name must contain at least 2 characters")

        return value

    @model_validator(mode="after")
    def validate_update(self):

        if not self.model_fields_set:
            raise ValueError("At least one field must be provided for update")

        if "name" in self.model_fields_set and self.name is None:
            raise ValueError("Category name cannot be null")

        if "is_active" in self.model_fields_set and self.is_active is None:
            raise ValueError("is_active cannot be null")

        return self


class FeeCategoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime


# ==========================================
# ACADEMIC YEAR VALIDATION
# ==========================================


def validate_academic_year(value: str) -> str:

    start_year, end_year = map(int, value.split("-"))

    if end_year != start_year + 1:
        raise ValueError("Academic year must contain consecutive years")

    return value


# ==========================================
# FEE STRUCTURE CREATE SCHEMA
# ==========================================


class FeeStructureCreate(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    name: str = Field(
        min_length=2,
        max_length=150,
    )

    academic_year: str = Field(
        pattern=r"^[0-9]{4}-[0-9]{4}$",
    )

    program: str = Field(
        min_length=2,
        max_length=100,
    )

    semester: int = Field(
        ge=1,
        le=12,
    )

    @field_validator("academic_year")
    @classmethod
    def check_academic_year(cls, value: str) -> str:
        return validate_academic_year(value)

    @field_validator("name", "program")
    @classmethod
    def normalize_text(cls, value: str) -> str:
        value = " ".join(value.split())

        if len(value) < 2:
            raise ValueError("Value must contain at least 2 characters")

        return value


# ==========================================
# FEE STRUCTURE UPDATE SCHEMA
# ==========================================


class FeeStructureUpdate(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    name: str | None = Field(
        default=None,
        min_length=2,
        max_length=150,
    )

    academic_year: str | None = Field(
        default=None,
        pattern=r"^[0-9]{4}-[0-9]{4}$",
    )

    program: str | None = Field(
        default=None,
        min_length=2,
        max_length=100,
    )

    semester: int | None = Field(
        default=None,
        ge=1,
        le=12,
    )

    @field_validator("academic_year")
    @classmethod
    def check_academic_year(cls, value: str | None) -> str | None:

        if value is None:
            return None

        return validate_academic_year(value)

    @field_validator("name", "program")
    @classmethod
    def normalize_text(cls, value: str | None) -> str | None:

        if value is None:
            return None

        value = " ".join(value.split())

        if len(value) < 2:
            raise ValueError("Value must contain at least 2 characters")

        return value

    @model_validator(mode="after")
    def validate_update(self):

        if not self.model_fields_set:
            raise ValueError("At least one field must be provided")

        for field_name in self.model_fields_set:
            if getattr(self, field_name) is None:
                raise ValueError(f"{field_name} cannot be null")

        return self


# ==========================================
# FEE STRUCTURE ITEM CREATE SCHEMA
# ==========================================


class FeeStructureItemCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    fee_category_id: int = Field(gt=0)

    amount: Decimal = Field(
        gt=0,
        max_digits=12,
        decimal_places=2,
    )


# ==========================================
# FEE STRUCTURE ITEM UPDATE SCHEMA
# ==========================================


class FeeStructureItemUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    amount: Decimal = Field(
        gt=0,
        max_digits=12,
        decimal_places=2,
    )


# ==========================================
# FEE STRUCTURE ITEM RESPONSE SCHEMA
# ==========================================


class FeeStructureItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    fee_structure_id: int
    fee_category_id: int
    amount: Decimal
    category: FeeCategoryResponse


# ==========================================
# FEE STRUCTURE SUMMARY RESPONSE
# ==========================================


class FeeStructureSummaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    academic_year: str
    program: str
    semester: int
    status: FeeStructureStatus
    total_amount: Decimal
    created_by: int
    created_at: datetime
    updated_at: datetime


# ==========================================
# COMPLETE FEE STRUCTURE RESPONSE
# ==========================================


class FeeStructureResponse(FeeStructureSummaryResponse):
    items: list[FeeStructureItemResponse]


# ==========================================
# STUDENT FEE ALLOCATION CREATE SCHEMA
# ==========================================


class StudentFeeAllocationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    student_id: int = Field(gt=0)

    fee_structure_id: int = Field(gt=0)

    due_date: date

    @field_validator("due_date")
    @classmethod
    def validate_due_date(cls, value: date) -> date:

        if value < date.today():
            raise ValueError("Due date cannot be in the past")

        return value


# ==========================================
# STUDENT SUMMARY SCHEMA
# ==========================================


class AllocationStudentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str


# ==========================================
# ALLOCATION FEE STRUCTURE SUMMARY
# ==========================================


class AllocationStructureResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    academic_year: str
    program: str
    semester: int
    status: FeeStructureStatus


# ==========================================
# STUDENT FEE ALLOCATION RESPONSE
# ==========================================


class StudentFeeAllocationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    student_id: int
    fee_structure_id: int

    total_amount: Decimal
    paid_amount: Decimal
    outstanding_amount: Decimal
    concession_amount: Decimal
    net_payable_amount: Decimal

    due_date: date
    status: FeeAllocationStatus

    allocated_by: int

    created_at: datetime
    updated_at: datetime

    structure: AllocationStructureResponse


# ==========================================
# STAFF ALLOCATION DETAILS RESPONSE
# ==========================================


class StudentFeeAllocationDetailResponse(StudentFeeAllocationResponse):
    student: AllocationStudentResponse
