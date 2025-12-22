"""Create indicators table (GIBD migration stub)

Revision ID: 0001_create_indicators_table
Revises:
Create Date: 2024-01-01 00:00:00.000000

This is a stub migration representing the existing GIBD database migration.
The indicators and ws_dse_daily_prices tables already exist in the GIBD database.
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0001_create_indicators_table"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """
    Stub - tables already exist in GIBD database.

    Existing tables:
    - ws_dse_daily_prices
    - indicators
    - ws_latest_stock_price
    """
    pass


def downgrade() -> None:
    """Stub - do not drop GIBD tables."""
    pass
