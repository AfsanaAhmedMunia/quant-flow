"""Add Quant-Flow tables to GIBD database

Revision ID: df302a87f0c5
Revises: add_exit_tracking_001
Create Date: 2025-12-22 19:55:21.514771

"""

from typing import Sequence, Union

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "df302a87f0c5"
down_revision: Union[str, Sequence[str], None] = (
    "0001_create_indicators_table"  # Build on existing GIBD migrations
)
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create Quant-Flow tables in GIBD database."""

    # Create stock_profiles table
    op.create_table(
        "stock_profiles",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("ticker", sa.Text(), nullable=False),
        sa.Column("rsi_overbought", sa.Numeric(precision=5, scale=2), server_default="70.0"),
        sa.Column("rsi_oversold", sa.Numeric(precision=5, scale=2), server_default="30.0"),
        sa.Column("volatility_category", sa.Text(), nullable=True),
        sa.Column("avg_true_range", sa.Numeric(precision=12, scale=2), nullable=True),
        sa.Column("typical_volume", sa.BigInteger(), nullable=True),
        sa.Column("high_volume_threshold", sa.BigInteger(), nullable=True),
        sa.Column("support_levels", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("resistance_levels", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("last_calibrated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("calibration_period_days", sa.Integer(), server_default="365"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("ticker"),
        sa.CheckConstraint(
            "volatility_category IN ('low', 'medium', 'high')", name="ck_volatility_category"
        ),
    )
    op.create_index("idx_stock_profiles_ticker", "stock_profiles", ["ticker"])

    # Create signal_history table
    op.create_table(
        "signal_history",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("ticker", sa.Text(), nullable=False),
        sa.Column("signal_date", sa.Date(), nullable=False),
        sa.Column("signal_type", sa.Text(), nullable=False),
        sa.Column("confidence", sa.Numeric(precision=4, scale=3), nullable=True),
        sa.Column("entry_price", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("target_price", sa.Numeric(precision=12, scale=2), nullable=True),
        sa.Column("stop_loss", sa.Numeric(precision=12, scale=2), nullable=True),
        sa.Column("decision_tree", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("indicators_snapshot", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("market_regime", sa.Text(), nullable=True),
        sa.Column("outcome_date", sa.Date(), nullable=True),
        sa.Column("outcome_price", sa.Numeric(precision=12, scale=2), nullable=True),
        sa.Column("outcome_result", sa.Text(), nullable=True),
        sa.Column("return_pct", sa.Numeric(precision=8, scale=3), nullable=True),
        sa.Column("exit_signal_date", sa.Date(), nullable=True),
        sa.Column("exit_signal_type", sa.Text(), nullable=True),
        sa.Column("exit_reason", sa.Text(), nullable=True),
        sa.Column("actual_exit_date", sa.Date(), nullable=True),
        sa.Column("actual_exit_price", sa.Numeric(precision=12, scale=2), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("ticker", "signal_date", name="uq_signal_history_ticker_date"),
        sa.CheckConstraint(
            "signal_type IN ('BUY', 'SELL', 'HOLD', 'STRONG_BUY', 'STRONG_SELL')",
            name="ck_signal_type",
        ),
        sa.CheckConstraint("confidence >= 0.0 AND confidence <= 1.0", name="ck_confidence"),
        sa.CheckConstraint(
            "outcome_result IN ('target_hit', 'stop_loss', 'partial', 'expired', 'error')",
            name="ck_outcome_result",
        ),
    )
    op.create_index("idx_signal_history_ticker_date", "signal_history", ["ticker", "signal_date"])
    op.create_index("idx_signal_history_signal_type", "signal_history", ["signal_type"])
    op.create_index("idx_signal_history_outcome", "signal_history", ["outcome_result"])

    # Create market_regimes table
    op.create_table(
        "market_regimes",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("regime_date", sa.Date(), nullable=False),
        sa.Column("regime_type", sa.Text(), nullable=False),
        sa.Column("confidence", sa.Numeric(precision=4, scale=3), nullable=True),
        sa.Column("dse_broad_index", sa.Numeric(precision=12, scale=2), nullable=True),
        sa.Column("dse_30_index", sa.Numeric(precision=12, scale=2), nullable=True),
        sa.Column("market_breadth", sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column("volatility_index", sa.Numeric(precision=8, scale=4), nullable=True),
        sa.Column("total_market_volume", sa.BigInteger(), nullable=True),
        sa.Column("avg_stock_volume", sa.BigInteger(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("extra_metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("regime_date"),
        sa.CheckConstraint(
            "regime_type IN ('bull', 'bear', 'sideways', 'volatile')", name="ck_regime_type"
        ),
    )
    op.create_index("idx_market_regimes_date", "market_regimes", ["regime_date"])
    op.create_index("idx_market_regimes_type", "market_regimes", ["regime_type"])


def downgrade() -> None:
    """Drop Quant-Flow tables from GIBD database."""
    # Drop tables in reverse order
    op.drop_index("idx_market_regimes_type", table_name="market_regimes")
    op.drop_index("idx_market_regimes_date", table_name="market_regimes")
    op.drop_table("market_regimes")

    op.drop_index("idx_signal_history_outcome", table_name="signal_history")
    op.drop_index("idx_signal_history_signal_type", table_name="signal_history")
    op.drop_index("idx_signal_history_ticker_date", table_name="signal_history")
    op.drop_table("signal_history")

    op.drop_index("idx_stock_profiles_ticker", table_name="stock_profiles")
    op.drop_table("stock_profiles")
