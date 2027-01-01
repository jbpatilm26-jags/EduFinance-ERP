"""enforce case insensitive fee category uniqueness

Revision ID: b9047d84469b
Revises: 660d6e077056
Create Date: 2026-12-31 19:18:47.429290

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b9047d84469b'
down_revision: Union[str, Sequence[str], None] = '660d6e077056'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_index(
        "uq_fee_category_name_lower",
        "fee_categories",
        [sa.text("lower(name)")],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index(
        "uq_fee_category_name_lower",
        table_name="fee_categories",
    )
