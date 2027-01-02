from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class ReceiptCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    payment_id: int = Field(gt=0)


class ReceiptResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int

    payment_id: int

    student_id: int

    receipt_number: str

    transaction_reference: str

    student_name: str

    student_email: str

    fee_structure_name: str

    program: str

    academic_year: str

    semester: int

    amount: Decimal

    payment_method: str

    payment_date: datetime

    issued_at: datetime


class ReceiptSummaryResponse(BaseModel):
    total_receipts: int

    total_receipted_amount: Decimal
