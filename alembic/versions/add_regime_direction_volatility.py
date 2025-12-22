"""Add trend_direction and volatility_level to market_regimes

Revision ID: add_regime_direction_volatility
Revises: add_performance_indexes
Create Date: 2025-12-23

Adds new columns to market_regimes table for enhanced regime classification.
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "add_regime_direction_volatility"
down_revision: Union[str, Sequence[str], None] = "add_performance_indexes"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add trend_direction and volatility_level columns."""
    op.add_column(
        "market_regimes",
        sa.Column("trend_direction", sa.Text(), nullable=True),
    )
    op.add_column(
        "market_regimes",
        sa.Column("volatility_level", sa.Text(), nullable=True),
    )

    # Add check constraints for valid values
    op.execute(
        """
        ALTER TABLE market_regimes
        ADD CONSTRAINT ck_trend_direction
        CHECK (trend_direction IN ('uptrend', 'downtrend', 'sideways'))
        """
    )
    op.execute(
        """
        ALTER TABLE market_regimes
        ADD CONSTRAINT ck_volatility_level
        CHECK (volatility_level IN ('low', 'medium', 'high'))
        """
    )


def downgrade() -> None:
    """Remove trend_direction and volatility_level columns."""
    op.execute("ALTER TABLE market_regimes DROP CONSTRAINT IF EXISTS ck_trend_direction")
    op.execute("ALTER TABLE market_regimes DROP CONSTRAINT IF EXISTS ck_volatility_level")
    op.drop_column("market_regimes", "volatility_level")
    op.drop_column("market_regimes", "trend_direction")
