"""Database module for quant-flow.

Provides:
- Connection pooling with SQLAlchemy
- Session management with context managers
- Retry logic with exponential backoff
- ORM models and migrations
- Batch query utilities for performance
"""

from src.database.batch_queries import (
    batch_insert_signals,
    batch_update_signal_outcomes,
    fetch_indicators_batch,
    fetch_latest_indicators,
    fetch_latest_prices,
    fetch_prices_batch,
    fetch_profiles_batch,
    fetch_regimes_range,
    fetch_signals_batch,
    get_signal_statistics,
    get_ticker_performance_summary,
)
from src.database.connection import (
    DatabaseConnection,
    SessionManager,
    get_database_url,
    get_db_connection,
    get_db_context,
    get_db_session,
)
from src.database.models import (
    Base,
    Indicator,
    MarketRegime,
    SignalHistory,
    StockProfile,
    WsDseDailyPrice,
)

__all__ = [
    # Connection management
    "DatabaseConnection",
    "SessionManager",
    "get_database_url",
    "get_db_connection",
    "get_db_session",
    "get_db_context",
    # ORM Models
    "Base",
    "WsDseDailyPrice",
    "Indicator",
    "StockProfile",
    "SignalHistory",
    "MarketRegime",
    # Batch queries
    "fetch_prices_batch",
    "fetch_latest_prices",
    "fetch_indicators_batch",
    "fetch_latest_indicators",
    "fetch_signals_batch",
    "batch_insert_signals",
    "batch_update_signal_outcomes",
    "fetch_profiles_batch",
    "fetch_regimes_range",
    "get_signal_statistics",
    "get_ticker_performance_summary",
]
