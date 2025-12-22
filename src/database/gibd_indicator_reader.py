"""Service to read computed indicators from GIBD's indicators table.

This module provides a clean interface for reading pre-computed technical indicators
from the GIBD database. Indicators are stored in JSONB format with all indicator
values for a ticker/date combination in a single row.

Example usage:
    with get_db_context() as session:
        reader = GIBDIndicatorReader(session)
        indicators = reader.get_indicators('GP', date(2025, 12, 22))
        # Returns: {"SMA_20": 450.5, "RSI_14": 62.5, "MACD_line_12_26_9": 3.45, ...}
"""

import logging
from datetime import date
from typing import Optional

from sqlalchemy.orm import Session

from src.database.models import Indicator

logger = logging.getLogger(__name__)


class GIBDIndicatorReader:
    """Read pre-computed indicators from GIBD indicators table.

    This service provides read-only access to indicators computed by the GIBD system.
    All indicators for a ticker/date are stored in a single JSONB column.
    """

    def __init__(self, session: Session):
        """Initialize reader with database session.

        Args:
            session: SQLAlchemy database session
        """
        self.session = session

    def get_indicators(self, ticker: str, trading_date: date) -> Optional[dict]:
        """Fetch computed indicators for a ticker on a specific date.

        Args:
            ticker: Stock ticker symbol (e.g., 'GP', 'SQURPHARMA')
            trading_date: Trading date to fetch indicators for

        Returns:
            Dict with indicator values from JSONB column, or None if not found.

            Example return value:
            {
                "SMA_20": 450.5,
                "SMA_50": 445.2,
                "RSI_14": 62.5,
                "MACD_line_12_26_9": 3.45,
                "MACD_signal_12_26_9": 2.10,
                "ATR_14": 12.34,
                ...
            }

        Note:
            - Returns None if no indicators found for ticker/date
            - Returns None if indicators have status other than 'CALCULATED'
            - All indicators for the date are returned in a single dict
        """
        try:
            record = (
                self.session.query(Indicator)
                .filter_by(scrip=ticker, trading_date=trading_date)
                .first()
            )

            if not record:
                logger.debug(f"No indicators found for {ticker} on {trading_date}")
                return None

            if record.status != "CALCULATED":
                logger.warning(
                    f"Indicators for {ticker} on {trading_date} have status: {record.status}"
                )
                return None

            return record.indicators

        except Exception as e:
            logger.error(f"Error fetching indicators for {ticker} on {trading_date}: {e}")
            return None

    def has_indicators(self, ticker: str, trading_date: date) -> bool:
        """Check if indicators exist for ticker and date.

        Args:
            ticker: Stock ticker symbol
            trading_date: Trading date to check

        Returns:
            True if CALCULATED indicators exist, False otherwise
        """
        try:
            count = (
                self.session.query(Indicator)
                .filter_by(scrip=ticker, trading_date=trading_date, status="CALCULATED")
                .count()
            )
            return count > 0

        except Exception as e:
            logger.error(f"Error checking indicators for {ticker} on {trading_date}: {e}")
            return False

    def get_indicator_value(
        self, ticker: str, trading_date: date, indicator_name: str
    ) -> Optional[float]:
        """Get a single indicator value.

        Args:
            ticker: Stock ticker symbol
            trading_date: Trading date
            indicator_name: Name of indicator (e.g., 'RSI_14', 'SMA_20')

        Returns:
            Indicator value as float, or None if not found

        Example:
            >>> reader.get_indicator_value('GP', date(2025, 12, 22), 'RSI_14')
            62.5
        """
        indicators = self.get_indicators(ticker, trading_date)
        if not indicators:
            return None

        value = indicators.get(indicator_name)
        if value is None:
            logger.debug(f"Indicator {indicator_name} not found for {ticker} on {trading_date}")
            return None

        try:
            return float(value)
        except (ValueError, TypeError):
            logger.warning(
                f"Could not convert {indicator_name} value to float: {value}"
            )
            return None

    def get_latest_indicators_date(self, ticker: str) -> Optional[date]:
        """Get the most recent date for which indicators are available.

        Args:
            ticker: Stock ticker symbol

        Returns:
            Latest trading date with indicators, or None if no data
        """
        try:
            result = (
                self.session.query(Indicator.trading_date)
                .filter_by(scrip=ticker, status="CALCULATED")
                .order_by(Indicator.trading_date.desc())
                .first()
            )

            if result:
                return result[0]
            return None

        except Exception as e:
            logger.error(f"Error getting latest indicators date for {ticker}: {e}")
            return None

    def get_available_indicator_names(self, ticker: str, trading_date: date) -> list[str]:
        """Get list of available indicator names for a ticker and date.

        Args:
            ticker: Stock ticker symbol
            trading_date: Trading date

        Returns:
            List of indicator names (dict keys from JSONB column)

        Example:
            >>> reader.get_available_indicator_names('GP', date(2025, 12, 22))
            ['SMA_20', 'SMA_50', 'RSI_14', 'MACD_line_12_26_9', 'ATR_14', ...]
        """
        indicators = self.get_indicators(ticker, trading_date)
        if not indicators:
            return []

        return list(indicators.keys())

    def get_indicators_batch(
        self, ticker: str, start_date: date, end_date: date
    ) -> dict[date, dict]:
        """Get indicators for a date range.

        Args:
            ticker: Stock ticker symbol
            start_date: Start date (inclusive)
            end_date: End date (inclusive)

        Returns:
            Dict mapping trading_date to indicators dict

        Example:
            >>> reader.get_indicators_batch('GP', date(2025, 12, 1), date(2025, 12, 31))
            {
                date(2025, 12, 1): {"SMA_20": 445.0, "RSI_14": 60.0, ...},
                date(2025, 12, 2): {"SMA_20": 447.5, "RSI_14": 61.5, ...},
                ...
            }
        """
        try:
            records = (
                self.session.query(Indicator)
                .filter(
                    Indicator.scrip == ticker,
                    Indicator.trading_date >= start_date,
                    Indicator.trading_date <= end_date,
                    Indicator.status == "CALCULATED",
                )
                .order_by(Indicator.trading_date)
                .all()
            )

            result = {record.trading_date: record.indicators for record in records}

            logger.debug(
                f"Fetched indicators for {ticker} from {start_date} to {end_date}: "
                f"{len(result)} days"
            )

            return result

        except Exception as e:
            logger.error(
                f"Error fetching indicators batch for {ticker} "
                f"from {start_date} to {end_date}: {e}"
            )
            return {}

    def get_coverage_stats(self, start_date: date, end_date: date) -> dict:
        """Get indicator coverage statistics for a date range.

        Useful for monitoring data quality and identifying gaps.

        Args:
            start_date: Start date (inclusive)
            end_date: End date (inclusive)

        Returns:
            Dict with coverage statistics:
            {
                "total_tickers": int,
                "total_dates": int,
                "total_records": int,
                "calculated_records": int,
                "pending_records": int,
                "failed_records": int,
                "coverage_pct": float,
            }
        """
        try:
            from sqlalchemy import distinct, func

            from src.database.models import WsDseDailyPrice

            # Count unique tickers with price data
            ticker_count = (
                self.session.query(func.count(distinct(WsDseDailyPrice.txn_scrip)))
                .filter(
                    WsDseDailyPrice.txn_date >= start_date,
                    WsDseDailyPrice.txn_date <= end_date,
                )
                .scalar()
            )

            # Count trading dates
            date_count = (
                self.session.query(func.count(distinct(WsDseDailyPrice.txn_date)))
                .filter(
                    WsDseDailyPrice.txn_date >= start_date,
                    WsDseDailyPrice.txn_date <= end_date,
                )
                .scalar()
            )

            # Count indicator records by status
            total_records = (
                self.session.query(func.count(Indicator.scrip))
                .filter(
                    Indicator.trading_date >= start_date,
                    Indicator.trading_date <= end_date,
                )
                .scalar()
            )

            calculated_records = (
                self.session.query(func.count(Indicator.scrip))
                .filter(
                    Indicator.trading_date >= start_date,
                    Indicator.trading_date <= end_date,
                    Indicator.status == "CALCULATED",
                )
                .scalar()
            )

            # Calculate coverage
            expected_records = ticker_count * date_count
            coverage_pct = (
                (calculated_records / expected_records * 100) if expected_records > 0 else 0.0
            )

            return {
                "total_tickers": ticker_count,
                "total_dates": date_count,
                "expected_records": expected_records,
                "total_records": total_records,
                "calculated_records": calculated_records,
                "pending_records": total_records - calculated_records,
                "coverage_pct": round(coverage_pct, 2),
            }

        except Exception as e:
            logger.error(f"Error getting coverage stats: {e}")
            return {}
