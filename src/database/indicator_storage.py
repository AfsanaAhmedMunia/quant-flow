"""Indicator storage service for managing daily technical indicator snapshots.

DEPRECATED: This service was designed for the old schema with scrip_id foreign keys.
GIBD integration uses a different structure with JSONB indicators and ticker strings.
This file is kept for backward compatibility but should not be used in new code.

This module provides high-level methods to store and retrieve technical indicators
from the database using efficient JSONB storage for complex multi-value indicators.
"""

import logging
from datetime import date
from typing import Any

from sqlalchemy.orm import Session

from src.database.models import Indicator

logger = logging.getLogger(__name__)


class IndicatorStorageService:
    """Service for storing and retrieving daily indicator snapshots.

    DEPRECATED: This service is no longer compatible with GIBD integration.
    Use indicator_pipeline.py methods to read from GIBD indicators table instead.
    """

    def __init__(self, session: Session):
        """Initialize storage service with database session.

        Args:
            session: SQLAlchemy database session
        """
        logger.warning(
            "IndicatorStorageService is DEPRECATED and incompatible with GIBD integration. "
            "Use indicator_pipeline.py methods instead."
        )
        self.session = session
        self._scrip_cache: dict[str, int] = {}  # symbol -> scrip_id cache

    def _get_scrip_id(self, symbol: str) -> int | None:
        """Get scrip ID for symbol, with caching.

        DEPRECATED: No longer functional with GIBD integration.

        Args:
            symbol: Stock ticker symbol

        Returns:
            None (method is non-functional)
        """
        logger.error(
            f"_get_scrip_id called for {symbol} but method is deprecated. "
            "Use indicator_pipeline.py to read GIBD indicators instead."
        )
        return None

    def store_indicator(
        self,
        symbol: str,
        indicator_date: date,
        indicator_name: str,
        value: dict[str, Any] | float | int,
    ) -> bool:
        """Store a single indicator value.

        Args:
            symbol: Stock ticker symbol
            indicator_date: Date for the indicator
            indicator_name: Name of indicator (e.g., "rsi", "macd", "sma_20")
            value: Indicator value (scalar or dict for complex indicators)

        Returns:
            True if stored successfully, False otherwise
        """
        scrip_id = self._get_scrip_id(symbol)
        if not scrip_id:
            logger.error(f"Scrip not found: {symbol}")
            return False

        # Convert scalar to dict for consistent storage
        value_dict: dict[str, Any] = {"value": value} if isinstance(value, int | float) else value

        try:
            # Check if indicator already exists
            existing = (
                self.session.query(Indicator)
                .filter_by(scrip_id=scrip_id, date=indicator_date, indicator_name=indicator_name)
                .first()
            )

            if existing:
                # Update existing
                existing.value = value_dict
                logger.debug(f"Updated indicator: {symbol} {indicator_date} {indicator_name}")
            else:
                # Create new
                indicator = Indicator(
                    scrip_id=scrip_id,
                    date=indicator_date,
                    indicator_name=indicator_name,
                    value=value_dict,
                )
                self.session.add(indicator)
                logger.debug(f"Stored indicator: {symbol} {indicator_date} {indicator_name}")

            self.session.commit()
            return True

        except Exception as e:
            logger.error(f"Error storing indicator: {e}", exc_info=True)
            self.session.rollback()
            return False

    def store_indicators(
        self, symbol: str, indicator_date: date, indicators: dict[str, Any]
    ) -> int:
        """Store multiple indicators for a symbol and date.

        Args:
            symbol: Stock ticker symbol
            indicator_date: Date for indicators
            indicators: Dict mapping indicator name to value
                       e.g., {"rsi": 65.5, "macd": {"macd": 2.5, "signal": 2.1}}

        Returns:
            Number of indicators successfully stored
        """
        scrip_id = self._get_scrip_id(symbol)
        if not scrip_id:
            logger.error(f"Scrip not found: {symbol}")
            return 0

        stored_count = 0

        try:
            for indicator_name, value in indicators.items():
                # Convert scalar to dict for consistent storage
                value_dict: dict[str, Any] = (
                    {"value": value} if isinstance(value, int | float) else value
                )

                # Check if exists
                existing = (
                    self.session.query(Indicator)
                    .filter_by(
                        scrip_id=scrip_id, date=indicator_date, indicator_name=indicator_name
                    )
                    .first()
                )

                if existing:
                    existing.value = value_dict
                else:
                    indicator = Indicator(
                        scrip_id=scrip_id,
                        date=indicator_date,
                        indicator_name=indicator_name,
                        value=value_dict,
                    )
                    self.session.add(indicator)

                stored_count += 1

            self.session.commit()
            logger.info(f"Stored {stored_count} indicators for {symbol} on {indicator_date}")
            return stored_count

        except Exception as e:
            logger.error(f"Error storing indicators: {e}", exc_info=True)
            self.session.rollback()
            return 0

    def get_indicator(
        self, symbol: str, indicator_date: date, indicator_name: str
    ) -> dict[str, Any] | None:
        """Retrieve a single indicator value.

        Args:
            symbol: Stock ticker symbol
            indicator_date: Date for the indicator
            indicator_name: Name of indicator

        Returns:
            Indicator value dict or None if not found
        """
        scrip_id = self._get_scrip_id(symbol)
        if not scrip_id:
            return None

        try:
            indicator = (
                self.session.query(Indicator)
                .filter_by(scrip_id=scrip_id, date=indicator_date, indicator_name=indicator_name)
                .first()
            )

            if indicator:
                result: dict[str, Any] = indicator.value
                return result
            return None

        except Exception as e:
            logger.error(f"Error retrieving indicator: {e}", exc_info=True)
            return None

    def get_indicators(self, symbol: str, indicator_date: date) -> dict[str, dict[str, Any]] | None:
        """Retrieve all indicators for a symbol and date.

        Args:
            symbol: Stock ticker symbol
            indicator_date: Date for indicators

        Returns:
            Dict mapping indicator name to value, or None if scrip not found
        """
        scrip_id = self._get_scrip_id(symbol)
        if not scrip_id:
            return None

        try:
            indicators = (
                self.session.query(Indicator)
                .filter_by(scrip_id=scrip_id, date=indicator_date)
                .all()
            )

            result = {ind.indicator_name: ind.value for ind in indicators}
            return result if result else None

        except Exception as e:
            logger.error(f"Error retrieving indicators: {e}", exc_info=True)
            return None

    def get_indicators_range(
        self, symbol: str, start_date: date, end_date: date, indicator_name: str | None = None
    ) -> list[dict[str, Any]]:
        """Retrieve indicators for a date range.

        Args:
            symbol: Stock ticker symbol
            start_date: Start date (inclusive)
            end_date: End date (inclusive)
            indicator_name: Optional specific indicator to retrieve

        Returns:
            List of dicts with keys: date, indicator_name, value
        """
        scrip_id = self._get_scrip_id(symbol)
        if not scrip_id:
            return []

        try:
            query = (
                self.session.query(Indicator)
                .filter(Indicator.scrip_id == scrip_id)
                .filter(Indicator.date >= start_date)
                .filter(Indicator.date <= end_date)
            )

            if indicator_name:
                query = query.filter(Indicator.indicator_name == indicator_name)

            indicators = query.order_by(Indicator.date, Indicator.indicator_name).all()

            return [
                {
                    "date": ind.date,
                    "indicator_name": ind.indicator_name,
                    "value": ind.value,
                }
                for ind in indicators
            ]

        except Exception as e:
            logger.error(f"Error retrieving indicators range: {e}", exc_info=True)
            return []

    def get_indicator_series(
        self, symbol: str, indicator_name: str, start_date: date, end_date: date
    ) -> list[tuple[date, Any]]:
        """Get time series of a specific indicator.

        Args:
            symbol: Stock ticker symbol
            indicator_name: Name of indicator
            start_date: Start date (inclusive)
            end_date: End date (inclusive)

        Returns:
            List of (date, value) tuples, sorted by date
        """
        scrip_id = self._get_scrip_id(symbol)
        if not scrip_id:
            return []

        try:
            indicators = (
                self.session.query(Indicator)
                .filter(Indicator.scrip_id == scrip_id)
                .filter(Indicator.indicator_name == indicator_name)
                .filter(Indicator.date >= start_date)
                .filter(Indicator.date <= end_date)
                .order_by(Indicator.date)
                .all()
            )

            return [(ind.date, ind.value) for ind in indicators]

        except Exception as e:
            logger.error(f"Error retrieving indicator series: {e}", exc_info=True)
            return []

    def delete_indicators(
        self, symbol: str, indicator_date: date, indicator_name: str | None = None
    ) -> int:
        """Delete indicators for a symbol and date.

        Args:
            symbol: Stock ticker symbol
            indicator_date: Date for indicators
            indicator_name: Optional specific indicator to delete (None = all)

        Returns:
            Number of indicators deleted
        """
        scrip_id = self._get_scrip_id(symbol)
        if not scrip_id:
            return 0

        try:
            query = self.session.query(Indicator).filter_by(scrip_id=scrip_id, date=indicator_date)

            if indicator_name:
                query = query.filter_by(indicator_name=indicator_name)

            count: int = query.count()
            query.delete()
            self.session.commit()

            logger.info(f"Deleted {count} indicators for {symbol} on {indicator_date}")
            return count

        except Exception as e:
            logger.error(f"Error deleting indicators: {e}", exc_info=True)
            self.session.rollback()
            return 0

    def get_latest_indicator_date(self, symbol: str, indicator_name: str) -> date | None:
        """Get the most recent date for which an indicator is available.

        Args:
            symbol: Stock ticker symbol
            indicator_name: Name of indicator

        Returns:
            Latest date or None if no data
        """
        scrip_id = self._get_scrip_id(symbol)
        if not scrip_id:
            return None

        try:
            result = (
                self.session.query(Indicator.date)
                .filter_by(scrip_id=scrip_id, indicator_name=indicator_name)
                .order_by(Indicator.date.desc())
                .first()
            )

            if result:
                latest_date: date = result[0]
                return latest_date
            return None

        except Exception as e:
            logger.error(f"Error getting latest indicator date: {e}", exc_info=True)
            return None

    def get_available_indicators(self, symbol: str, indicator_date: date) -> list[str]:
        """Get list of available indicator names for a symbol and date.

        Args:
            symbol: Stock ticker symbol
            indicator_date: Date to check

        Returns:
            List of indicator names
        """
        scrip_id = self._get_scrip_id(symbol)
        if not scrip_id:
            return []

        try:
            indicators = (
                self.session.query(Indicator.indicator_name)
                .filter_by(scrip_id=scrip_id, date=indicator_date)
                .distinct()
                .all()
            )

            return [ind[0] for ind in indicators]

        except Exception as e:
            logger.error(f"Error getting available indicators: {e}", exc_info=True)
            return []
