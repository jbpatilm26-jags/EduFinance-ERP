from datetime import date, datetime
from decimal import Decimal
from enum import Enum

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base

# ==========================================================
# STATUS ENUMERATIONS
# ==========================================================


class FeeStructureStatus(str, Enum):
    DRAFT = "draft"
    ACTIVE = "active"
    ARCHIVED = "archived"


class FeeAllocationStatus(str, Enum):
    UNPAID = "unpaid"
    PARTIALLY_PAID = "partially_paid"
    PAID = "paid"


# ==========================================================
# MODEL 1: FEE CATEGORY
# ==========================================================


class FeeCategory(Base):
    __tablename__ = "fee_categories"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    name: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False,
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        server_default="true",
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # Relationships
    items: Mapped[list["FeeStructureItem"]] = relationship(
        back_populates="category",
    )


Index(
    "uq_fee_category_name_lower",
    func.lower(FeeCategory.name),
    unique=True,
)
# ==========================================================
# MODEL 2: FEE STRUCTURE
# ==========================================================


class FeeStructure(Base):
    __tablename__ = "fee_structures"

    __table_args__ = (
        CheckConstraint(
            "semester >= 1 AND semester <= 12",
            name="ck_fee_structure_semester",
        ),
        UniqueConstraint(
            "name",
            "academic_year",
            "program",
            "semester",
            name="uq_fee_structure_identity",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    name: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    academic_year: Mapped[str] = mapped_column(
        String(9),
        nullable=False,
    )

    program: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    semester: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    status: Mapped[FeeStructureStatus] = mapped_column(
        SAEnum(
            FeeStructureStatus,
            name="fee_structure_status",
            values_callable=lambda enum: [item.value for item in enum],
        ),
        default=FeeStructureStatus.DRAFT,
        server_default="draft",
        nullable=False,
    )

    created_by: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # Relationships
    items: Mapped[list["FeeStructureItem"]] = relationship(
        back_populates="structure",
    )

    allocations: Mapped[list["StudentFeeAllocation"]] = relationship(
        back_populates="structure",
    )

    # Calculate total fee from individual fee components
    @property
    def total_amount(self) -> Decimal:
        return sum(
            (item.amount for item in self.items),
            Decimal("0.00"),
        )


# ==========================================================
# MODEL 3: FEE STRUCTURE ITEM
# ==========================================================


class FeeStructureItem(Base):
    __tablename__ = "fee_structure_items"

    __table_args__ = (
        UniqueConstraint(
            "fee_structure_id",
            "fee_category_id",
            name="uq_structure_category",
        ),
        CheckConstraint(
            "amount > 0",
            name="ck_fee_item_positive_amount",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    fee_structure_id: Mapped[int] = mapped_column(
        ForeignKey(
            "fee_structures.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    fee_category_id: Mapped[int] = mapped_column(
        ForeignKey(
            "fee_categories.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )

    # Relationships
    structure: Mapped["FeeStructure"] = relationship(
        back_populates="items",
    )

    category: Mapped["FeeCategory"] = relationship(
        back_populates="items",
    )


# ==========================================================
# MODEL 4: STUDENT FEE ALLOCATION
# ==========================================================


class StudentFeeAllocation(Base):
    __tablename__ = "student_fee_allocations"

    __table_args__ = (
        UniqueConstraint(
            "student_id",
            "fee_structure_id",
            name="uq_student_fee_allocation",
        ),
        CheckConstraint(
            "total_amount > 0",
            name="ck_allocation_positive_total",
        ),
        CheckConstraint(
            "paid_amount >= 0",
            name="ck_allocation_nonnegative_paid",
        ),
        CheckConstraint(
            "paid_amount <= total_amount",
            name="ck_allocation_paid_limit",
        ),
        CheckConstraint(
            "concession_amount >= 0",
            name="ck_allocation_nonnegative_concession",
        ),
        CheckConstraint(
            "paid_amount + concession_amount <= total_amount",
            name="ck_allocation_payment_concession_limit",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    student_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    fee_structure_id: Mapped[int] = mapped_column(
        ForeignKey(
            "fee_structures.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    total_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )

    paid_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        default=Decimal("0.00"),
        server_default="0.00",
        nullable=False,
    )

    concession_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        default=Decimal("0.00"),
        server_default="0.00",
        nullable=False,
    )

    due_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
    )

    status: Mapped[FeeAllocationStatus] = mapped_column(
        SAEnum(
            FeeAllocationStatus,
            name="fee_allocation_status",
            values_callable=lambda enum: [item.value for item in enum],
        ),
        default=FeeAllocationStatus.UNPAID,
        server_default="unpaid",
        nullable=False,
    )

    allocated_by: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # Relationships
    structure: Mapped["FeeStructure"] = relationship(
        back_populates="allocations",
    )
    student = relationship(
        "User",
        foreign_keys=[student_id],
    )
    allocator = relationship(
        "User",
        foreign_keys=[allocated_by],
    )

    # Calculate remaining unpaid fee after concessions.
    @property
    def outstanding_amount(self) -> Decimal:
        return self.total_amount - self.paid_amount - self.concession_amount

    @property
    def net_payable_amount(self) -> Decimal:
        return self.total_amount - self.concession_amount
