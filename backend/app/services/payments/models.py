from enum import Enum
from uuid import uuid4

from sqlalchemy import (
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import relationship

from app.database.session import Base


class PaymentMethod(str, Enum):
    UPI = "upi"
    CARD = "card"
    NET_BANKING = "net_banking"


class PaymentStatus(str, Enum):
    SUCCESSFUL = "successful"
    FAILED = "failed"


def generate_transaction_reference() -> str:
    return f"PAY-{uuid4().hex.upper()}"


class Payment(Base):
    __tablename__ = "payments"

    __table_args__ = (
        CheckConstraint(
            "amount > 0",
            name="ck_payment_positive_amount",
        ),
        UniqueConstraint(
            "student_id",
            "idempotency_key",
            name="uq_payment_student_idempotency",
        ),
        CheckConstraint(
            """
            (
                status = 'successful'
                AND gateway_reference IS NOT NULL
                AND failure_reason IS NULL
            )
            OR
            (
                status = 'failed'
                AND failure_reason IS NOT NULL
            )
            """,
            name="ck_payment_result_consistency",
        ),
    )

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    allocation_id = Column(
        Integer,
        ForeignKey(
            "student_fee_allocations.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    student_id = Column(
        Integer,
        ForeignKey(
            "users.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    transaction_reference = Column(
        String(64),
        unique=True,
        nullable=False,
        default=generate_transaction_reference,
    )

    idempotency_key = Column(
        String(100),
        nullable=False,
    )

    amount = Column(
        Numeric(12, 2),
        nullable=False,
    )

    payment_method = Column(
        SAEnum(
            PaymentMethod,
            name="payment_method",
            values_callable=lambda enum: [item.value for item in enum],
        ),
        nullable=False,
    )

    status = Column(
        SAEnum(
            PaymentStatus,
            name="payment_status",
            values_callable=lambda enum: [item.value for item in enum],
        ),
        nullable=False,
        index=True,
    )

    gateway_reference = Column(
        String(100),
        unique=True,
        nullable=True,
    )

    failure_reason = Column(
        String(500),
        nullable=True,
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    processed_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    allocation = relationship(
        "StudentFeeAllocation",
        foreign_keys=[allocation_id],
    )

    student = relationship(
        "User",
        foreign_keys=[student_id],
    )
