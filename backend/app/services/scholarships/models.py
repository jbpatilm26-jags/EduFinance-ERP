from decimal import Decimal
from enum import Enum

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import relationship

from app.database.session import Base


class ConcessionType(str, Enum):
    FIXED = "fixed"
    PERCENTAGE = "percentage"


class ScholarshipStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class ScholarshipScheme(Base):
    __tablename__ = "scholarship_schemes"

    id = Column(
        Integer,
        primary_key=True,
    )

    name = Column(
        String(150),
        nullable=False,
        unique=True,
    )

    description = Column(
        String(1000),
        nullable=True,
    )

    concession_type = Column(
        SAEnum(
            ConcessionType,
            name="concession_type",
            values_callable=lambda enum: [item.value for item in enum],
        ),
        nullable=False,
    )

    concession_value = Column(
        Numeric(12, 2),
        nullable=False,
    )

    is_active = Column(
        Boolean,
        nullable=False,
        default=True,
    )

    created_by = Column(
        Integer,
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    creator = relationship(
        "User",
        foreign_keys=[created_by],
    )

    applications = relationship(
        "ScholarshipApplication",
        back_populates="scheme",
    )

    __table_args__ = (
        CheckConstraint(
            "concession_value > 0",
            name="ck_scholarship_positive_value",
        ),
        CheckConstraint(
            "concession_type != 'percentage' OR concession_value <= 100",
            name="ck_scholarship_percentage_limit",
        ),
    )


class ScholarshipApplication(Base):
    __tablename__ = "scholarship_applications"

    id = Column(
        Integer,
        primary_key=True,
    )

    scheme_id = Column(
        Integer,
        ForeignKey(
            "scholarship_schemes.id",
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

    allocation_id = Column(
        Integer,
        ForeignKey(
            "student_fee_allocations.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    reason = Column(
        String(1000),
        nullable=False,
    )

    status = Column(
        SAEnum(
            ScholarshipStatus,
            name="scholarship_status",
            values_callable=lambda enum: [item.value for item in enum],
        ),
        nullable=False,
        default=ScholarshipStatus.PENDING,
        index=True,
    )

    # Preserve the scheme terms at application time.

    concession_type = Column(
        SAEnum(
            ConcessionType,
            name="concession_type",
            values_callable=lambda enum: [item.value for item in enum],
        ),
        nullable=False,
    )

    concession_value = Column(
        Numeric(12, 2),
        nullable=False,
    )

    approved_amount = Column(
        Numeric(12, 2),
        nullable=False,
        default=Decimal("0.00"),
    )

    review_remarks = Column(
        String(1000),
        nullable=True,
    )

    reviewed_by = Column(
        Integer,
        ForeignKey(
            "users.id",
            ondelete="RESTRICT",
        ),
        nullable=True,
    )

    applied_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    reviewed_at = Column(
        DateTime(timezone=True),
        nullable=True,
    )

    scheme = relationship(
        "ScholarshipScheme",
        back_populates="applications",
    )

    student = relationship(
        "User",
        foreign_keys=[student_id],
    )

    reviewer = relationship(
        "User",
        foreign_keys=[reviewed_by],
    )

    allocation = relationship(
        "StudentFeeAllocation",
    )

    __table_args__ = (
        UniqueConstraint(
            "scheme_id",
            "allocation_id",
            name="uq_scholarship_application",
        ),
        CheckConstraint(
            "approved_amount >= 0",
            name="ck_scholarship_approved_amount",
        ),
        CheckConstraint(
            "concession_value > 0",
            name="ck_application_positive_value",
        ),
        CheckConstraint(
            "concession_type != 'percentage' OR concession_value <= 100",
            name="ck_application_percentage_limit",
        ),
        CheckConstraint(
            "(status = 'approved' AND approved_amount > 0) "
            "OR (status != 'approved' AND approved_amount = 0)",
            name="ck_scholarship_status_amount",
        ),
        CheckConstraint(
            "(status = 'pending' "
            "AND reviewed_by IS NULL "
            "AND reviewed_at IS NULL) "
            "OR (status != 'pending' "
            "AND reviewed_by IS NOT NULL "
            "AND reviewed_at IS NOT NULL)",
            name="ck_scholarship_review_consistency",
        ),
    )


Index(
    "uq_scholarship_scheme_name_lower",
    func.lower(ScholarshipScheme.name),
    unique=True,
)
