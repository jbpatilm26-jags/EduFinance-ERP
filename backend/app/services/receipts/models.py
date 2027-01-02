from uuid import uuid4

from sqlalchemy import (
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    func,
)
from sqlalchemy.orm import relationship

from app.database.session import Base


def generate_receipt_number() -> str:
    return f"REC-{uuid4().hex.upper()}"


class Receipt(Base):
    __tablename__ = "receipts"

    __table_args__ = (
        CheckConstraint(
            "amount > 0",
            name="ck_receipt_positive_amount",
        ),
    )

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    payment_id = Column(
        Integer,
        ForeignKey(
            "payments.id",
            ondelete="RESTRICT",
        ),
        unique=True,
        nullable=False,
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

    receipt_number = Column(
        String(64),
        unique=True,
        nullable=False,
        default=generate_receipt_number,
    )

    transaction_reference = Column(
        String(64),
        nullable=False,
    )

    student_name = Column(
        String(200),
        nullable=False,
    )

    student_email = Column(
        String(320),
        nullable=False,
    )

    fee_structure_name = Column(
        String(150),
        nullable=False,
    )

    program = Column(
        String(100),
        nullable=False,
    )

    academic_year = Column(
        String(9),
        nullable=False,
    )

    semester = Column(
        Integer,
        nullable=False,
    )

    amount = Column(
        Numeric(12, 2),
        nullable=False,
    )

    payment_method = Column(
        String(30),
        nullable=False,
    )

    payment_date = Column(
        DateTime(timezone=True),
        nullable=False,
    )

    issued_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    payment = relationship("Payment")

    student = relationship(
        "User",
        foreign_keys=[student_id],
    )
