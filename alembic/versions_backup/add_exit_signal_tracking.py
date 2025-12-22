"""Add exit signal tracking columns to signal_history table.

Revision ID: add_exit_tracking_001
Revises: 8e0627b774ad
Create Date: 2025-12-22 00:00:00.000000

Add exit signal tracking fields for position lifecycle management (P4.3.2c).
"""

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision = "add_exit_tracking_001"
down_revision = "8e0627b774ad"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add exit signal tracking columns."""
    # Add exit signal tracking columns
    op.add_column(
        "signal_history",
        sa.Column("exit_signal_date", sa.Date(), nullable=True),
    )
    op.add_column(
        "signal_history",
        sa.Column("exit_price", sa.Numeric(12, 2), nullable=True),
    )
    op.add_column(
        "signal_history",
        sa.Column("exit_reason", sa.String(50), nullable=True),
    )
    op.add_column(
        "signal_history",
        sa.Column("actual_hold_days", sa.Integer(), nullable=True),
    )
    op.add_column(
        "signal_history",
        sa.Column("exit_confidence", sa.Float(), nullable=True),
    )
    op.add_column(
        "signal_history",
        sa.Column("trailing_stop_price", sa.Numeric(12, 2), nullable=True),
    )
    op.add_column(
        "signal_history",
        sa.Column("highest_high_since_entry", sa.Numeric(12, 2), nullable=True),
    )


def downgrade() -> None:
    """Remove exit signal tracking columns."""
    op.drop_column("signal_history", "exit_signal_date")
    op.drop_column("signal_history", "exit_price")
    op.drop_column("signal_history", "exit_reason")
    op.drop_column("signal_history", "actual_hold_days")
    op.drop_column("signal_history", "exit_confidence")
    op.drop_column("signal_history", "trailing_stop_price")
    op.drop_column("signal_history", "highest_high_since_entry")
