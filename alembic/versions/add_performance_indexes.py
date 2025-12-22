"""Add performance indexes for Phase 5.5.1

Revision ID: add_performance_indexes
Revises: df302a87f0c5
Create Date: 2025-12-23

Adds optimized indexes for:
- Frequently accessed query patterns
- Covering indexes to avoid table lookups
- Partial indexes for common filter conditions
"""

from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "add_performance_indexes"
down_revision: Union[str, Sequence[str], None] = "df302a87f0c5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add performance indexes."""

    # ==========================================================================
    # Signal History Indexes
    # ==========================================================================

    # Composite index for date range queries with ticker filter
    op.create_index(
        "idx_signal_history_date_ticker_type",
        "signal_history",
        ["signal_date", "ticker", "signal_type"],
    )

    # Index for confidence-based queries (frequently filtered)
    op.create_index(
        "idx_signal_history_confidence",
        "signal_history",
        ["confidence"],
    )

    # Partial index for pending signals (outcome_result IS NULL)
    op.execute(
        """
        CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_signal_history_pending
        ON signal_history (ticker, signal_date)
        WHERE outcome_result IS NULL
        """
    )

    # Partial index for completed signals with outcomes
    op.execute(
        """
        CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_signal_history_completed
        ON signal_history (ticker, signal_date, return_pct)
        WHERE outcome_result IS NOT NULL
        """
    )

    # Covering index for performance analysis queries
    op.execute(
        """
        CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_signal_history_analysis
        ON signal_history (ticker, signal_type, outcome_result)
        INCLUDE (confidence, return_pct, entry_price, target_price, stop_loss)
        """
    )

    # Index for exit tracking queries
    op.create_index(
        "idx_signal_history_exit_date",
        "signal_history",
        ["exit_signal_date"],
    )

    # ==========================================================================
    # Market Regimes Indexes
    # ==========================================================================

    # Composite index for regime lookups with date ranges
    op.create_index(
        "idx_market_regimes_date_type",
        "market_regimes",
        ["regime_date", "regime_type"],
    )

    # Index for confidence filtering
    op.create_index(
        "idx_market_regimes_confidence",
        "market_regimes",
        ["confidence"],
    )

    # ==========================================================================
    # Stock Profiles Indexes
    # ==========================================================================

    # Index for volatility-based queries
    op.create_index(
        "idx_stock_profiles_volatility",
        "stock_profiles",
        ["volatility_category"],
    )

    # Index for calibration date queries
    op.create_index(
        "idx_stock_profiles_calibration",
        "stock_profiles",
        ["last_calibrated_at"],
    )

    # ==========================================================================
    # Indicators Table Indexes (if not already present)
    # ==========================================================================

    # Covering index for common indicator lookups
    # Note: Only create if the table exists (GIBD managed)
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'indicators') THEN
                EXECUTE 'CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_indicators_date_status
                ON indicators (trading_date, status)';
            END IF;
        END $$;
        """
    )

    # ==========================================================================
    # ws_dse_daily_prices Indexes (if not already present)
    # ==========================================================================

    # Composite index for common OHLCV lookups
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'ws_dse_daily_prices') THEN
                EXECUTE 'CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_ws_dse_daily_prices_scrip_date
                ON ws_dse_daily_prices (txn_scrip, txn_date)';
            END IF;
        END $$;
        """
    )

    # Recent data access index (descending for latest first)
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'ws_dse_daily_prices') THEN
                EXECUTE 'CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_ws_dse_daily_prices_date_desc
                ON ws_dse_daily_prices (txn_date DESC, txn_scrip)';
            END IF;
        END $$;
        """
    )


def downgrade() -> None:
    """Remove performance indexes."""

    # Signal History indexes
    op.drop_index("idx_signal_history_date_ticker_type", table_name="signal_history")
    op.drop_index("idx_signal_history_confidence", table_name="signal_history")
    op.execute("DROP INDEX IF EXISTS idx_signal_history_pending")
    op.execute("DROP INDEX IF EXISTS idx_signal_history_completed")
    op.execute("DROP INDEX IF EXISTS idx_signal_history_analysis")
    op.drop_index("idx_signal_history_exit_date", table_name="signal_history")

    # Market Regimes indexes
    op.drop_index("idx_market_regimes_date_type", table_name="market_regimes")
    op.drop_index("idx_market_regimes_confidence", table_name="market_regimes")

    # Stock Profiles indexes
    op.drop_index("idx_stock_profiles_volatility", table_name="stock_profiles")
    op.drop_index("idx_stock_profiles_calibration", table_name="stock_profiles")

    # External table indexes (if they exist)
    op.execute("DROP INDEX IF EXISTS idx_indicators_date_status")
    op.execute("DROP INDEX IF EXISTS idx_ws_dse_daily_prices_scrip_date")
    op.execute("DROP INDEX IF EXISTS idx_ws_dse_daily_prices_date_desc")
