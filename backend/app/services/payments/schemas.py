from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.services.payments.models import (
    PaymentMethod,
    PaymentStatus,
)


class PaymentCreate(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    allocation_id: int = Field(gt=0)

    amount: Decimal = Field(
        gt=0,
        max_digits=12,
        decimal_places=2,
    )

    payment_method: PaymentMethod

    idempotency_key: str = Field(
        min_length=8,
        max_length=100,
    )

    simulation_result: Literal["success", "failure"] = "success"


class PaymentStudentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str


class PaymentStructureResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    academic_year: str
    program: str
    semester: int


class PaymentAllocationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    total_amount: Decimal
    paid_amount: Decimal
    outstanding_amount: Decimal
    status: str

    structure: PaymentStructureResponse


class PaymentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    allocation_id: int
    student_id: int

    transaction_reference: str
    amount: Decimal

    payment_method: PaymentMethod
    status: PaymentStatus

    gateway_reference: str | None
    failure_reason: str | None

    created_at: datetime
    processed_at: datetime

    allocation: PaymentAllocationResponse


class PaymentDetailResponse(PaymentResponse):
    student: PaymentStudentResponse


class PaymentSummaryResponse(BaseModel):
    total_transactions: int
    successful_transactions: int
    failed_transactions: int

    total_collected: Decimal

    upi_collected: Decimal
    card_collected: Decimal
    net_banking_collected: Decimal
