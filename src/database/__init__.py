"""Database module for quant-flow.

Provides:
- Connection pooling with SQLAlchemy
- Session management with context managers
- Retry logic with exponential backoff
- ORM models and migrations
"""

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
    Scrip,
    SignalHistory,
    StockData,
    StockProfile,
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
    "Scrip",
    "StockData",
    "Indicator",
    "StockProfile",
    "SignalHistory",
    "MarketRegime",
]
