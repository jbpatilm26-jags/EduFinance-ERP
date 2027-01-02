from datetime import datetime
from decimal import Decimal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_validator,
)

from app.services.scholarships.models import (
    ConcessionType,
    ScholarshipStatus,
)


class ScholarshipSchemeCreate(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    name: str = Field(
        min_length=3,
        max_length=150,
    )

    description: str | None = Field(
        default=None,
        max_length=1000,
    )

    concession_type: ConcessionType

    concession_value: Decimal = Field(
        gt=0,
        max_digits=12,
        decimal_places=2,
    )

    @model_validator(mode="after")
    def validate_percentage(self):
        if (
            self.concession_type == ConcessionType.PERCENTAGE
            and self.concession_value > 100
        ):
            raise ValueError("Percentage concession cannot exceed 100")

        return self


class ScholarshipSchemeStatusUpdate(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )

    is_active: bool


class ScholarshipSchemeResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
    )

    id: int
    name: str
    description: str | None
    concession_type: ConcessionType
    concession_value: Decimal
    is_active: bool
    created_by: int
    created_at: datetime
    updated_at: datetime


class ScholarshipApplicationCreate(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    scheme_id: int = Field(gt=0)

    allocation_id: int = Field(gt=0)

    reason: str = Field(
        min_length=10,
        max_length=1000,
    )


class ScholarshipReview(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    status: ScholarshipStatus

    remarks: str | None = Field(
        default=None,
        max_length=1000,
    )

    @model_validator(mode="after")
    def validate_review(self):
        if self.status == ScholarshipStatus.PENDING:
            raise ValueError("Review status must be approved or rejected")

        if self.status == ScholarshipStatus.REJECTED and not self.remarks:
            raise ValueError("Rejection remarks are required")

        return self


class ScholarshipStudentResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
    )

    id: int
    name: str
    email: str


class ScholarshipAllocationResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
    )

    id: int
    total_amount: Decimal
    paid_amount: Decimal
    concession_amount: Decimal
    outstanding_amount: Decimal


class ScholarshipApplicationResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
    )

    id: int
    scheme_id: int
    student_id: int
    allocation_id: int
    reason: str
    status: ScholarshipStatus

    concession_type: ConcessionType
    concession_value: Decimal
    approved_amount: Decimal

    review_remarks: str | None
    reviewed_by: int | None

    applied_at: datetime
    reviewed_at: datetime | None

    scheme: ScholarshipSchemeResponse
    student: ScholarshipStudentResponse
    allocation: ScholarshipAllocationResponse


class ScholarshipSummaryResponse(BaseModel):
    total_schemes: int
    active_schemes: int
    total_applications: int
    pending_applications: int
    approved_applications: int
    rejected_applications: int
    total_concession_amount: Decimal
