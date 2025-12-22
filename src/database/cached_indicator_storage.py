"""Cached indicator storage service with LRU cache for performance.

This module wraps the IndicatorStorageService with an LRU cache layer
to improve performance for frequently accessed indicators.
"""

import logging
from datetime import date
from typing import Any

from cachetools import TTLCache  # type: ignore[import-untyped]
from sqlalchemy.orm import Session

from src.database.indicator_storage import IndicatorStorageService

logger = logging.getLogger(__name__)


class CachedIndicatorStorageService(IndicatorStorageService):
    """Indicator storage service with caching layer.

    Extends IndicatorStorageService with:
    - LRU cache for recent indicator queries
    - TTL-based cache expiration (1 hour by default)
    - Cache statistics logging
    """

    def __init__(self, session: Session, cache_size: int = 1000, cache_ttl_seconds: int = 3600):
        """Initialize cached storage service.

        Args:
            session: SQLAlchemy database session
            cache_size: Maximum number of cached items (default: 1000)
            cache_ttl_seconds: Cache TTL in seconds (default: 3600 = 1 hour)
        """
        super().__init__(session)

        # TTL cache for indicator lookups
        # Key: (symbol, date, indicator_name) -> value
        self._cache: TTLCache = TTLCache(maxsize=cache_size, ttl=cache_ttl_seconds)

        # Cache statistics
        self._cache_hits = 0
        self._cache_misses = 0

        logger.info(
            f"Initialized cached indicator storage "
            f"(size={cache_size}, ttl={cache_ttl_seconds}s)"
        )

    def _make_cache_key(self, symbol: str, indicator_date: date, indicator_name: str) -> str:
        """Create cache key for indicator lookup.

        Args:
            symbol: Stock ticker symbol
            indicator_date: Date for indicator
            indicator_name: Name of indicator

        Returns:
            Cache key string
        """
        return f"{symbol}:{indicator_date}:{indicator_name}"

    def get_indicator(
        self, symbol: str, indicator_date: date, indicator_name: str
    ) -> dict[str, Any] | None:
        """Retrieve a single indicator value (with caching).

        Args:
            symbol: Stock ticker symbol
            indicator_date: Date for the indicator
            indicator_name: Name of indicator

        Returns:
            Indicator value dict or None if not found
        """
        cache_key = self._make_cache_key(symbol, indicator_date, indicator_name)

        # Check cache first
        if cache_key in self._cache:
            self._cache_hits += 1
            logger.debug(f"Cache HIT: {cache_key}")
            cached_value: dict[str, Any] = self._cache[cache_key]
            return cached_value

        # Cache miss - query database
        self._cache_misses += 1
        logger.debug(f"Cache MISS: {cache_key}")

        value = super().get_indicator(symbol, indicator_date, indicator_name)

        # Store in cache (even if None to avoid repeated lookups)
        if value is not None:
            self._cache[cache_key] = value

        return value

    def get_indicators(self, symbol: str, indicator_date: date) -> dict[str, dict[str, Any]] | None:
        """Retrieve all indicators for a symbol and date (with caching).

        Note: This caches individual indicators, not the full dict,
        to maximize cache hit rate across different query patterns.

        Args:
            symbol: Stock ticker symbol
            indicator_date: Date for indicators

        Returns:
            Dict mapping indicator name to value, or None if scrip not found
        """
        # Get from database
        indicators = super().get_indicators(symbol, indicator_date)

        # Cache individual indicators
        if indicators:
            for indicator_name, value in indicators.items():
                cache_key = self._make_cache_key(symbol, indicator_date, indicator_name)
                self._cache[cache_key] = value

        return indicators

    def store_indicator(
        self,
        symbol: str,
        indicator_date: date,
        indicator_name: str,
        value: dict[str, Any] | float | int,
    ) -> bool:
        """Store a single indicator value and invalidate cache.

        Args:
            symbol: Stock ticker symbol
            indicator_date: Date for the indicator
            indicator_name: Name of indicator
            value: Indicator value

        Returns:
            True if stored successfully, False otherwise
        """
        # Store in database
        success = super().store_indicator(symbol, indicator_date, indicator_name, value)

        if success:
            # Invalidate cache for this indicator
            cache_key = self._make_cache_key(symbol, indicator_date, indicator_name)
            self._cache.pop(cache_key, None)

        return success

    def store_indicators(
        self, symbol: str, indicator_date: date, indicators: dict[str, Any]
    ) -> int:
        """Store multiple indicators and invalidate cache.

        Args:
            symbol: Stock ticker symbol
            indicator_date: Date for indicators
            indicators: Dict mapping indicator name to value

        Returns:
            Number of indicators successfully stored
        """
        # Store in database
        count = super().store_indicators(symbol, indicator_date, indicators)

        if count > 0:
            # Invalidate cache for all stored indicators
            for indicator_name in indicators:
                cache_key = self._make_cache_key(symbol, indicator_date, indicator_name)
                self._cache.pop(cache_key, None)

        return count

    def delete_indicators(
        self, symbol: str, indicator_date: date, indicator_name: str | None = None
    ) -> int:
        """Delete indicators and invalidate cache.

        Args:
            symbol: Stock ticker symbol
            indicator_date: Date for indicators
            indicator_name: Optional specific indicator to delete

        Returns:
            Number of indicators deleted
        """
        # Delete from database
        count = super().delete_indicators(symbol, indicator_date, indicator_name)

        if count > 0:
            # Invalidate cache
            if indicator_name:
                # Specific indicator
                cache_key = self._make_cache_key(symbol, indicator_date, indicator_name)
                self._cache.pop(cache_key, None)
            else:
                # All indicators for this date - clear related cache entries
                # Note: This is a simple approach; for production, consider more efficient invalidation
                keys_to_remove = [
                    k for k in self._cache if k.startswith(f"{symbol}:{indicator_date}:")
                ]
                for key in keys_to_remove:
                    self._cache.pop(key, None)

        return count

    def clear_cache(self):
        """Clear all cached indicators."""
        self._cache.clear()
        logger.info("Indicator cache cleared")

    def get_cache_stats(self) -> dict[str, Any]:
        """Get cache statistics.

        Returns:
            Dict with cache stats: hits, misses, size, hit_rate
        """
        total = self._cache_hits + self._cache_misses
        hit_rate = self._cache_hits / total if total > 0 else 0.0

        return {
            "hits": self._cache_hits,
            "misses": self._cache_misses,
            "total_queries": total,
            "hit_rate": hit_rate,
            "cache_size": len(self._cache),
            "max_cache_size": self._cache.maxsize,
        }

    def log_cache_stats(self):
        """Log cache statistics."""
        stats = self.get_cache_stats()
        logger.info(
            f"Cache stats: {stats['hits']} hits, {stats['misses']} misses, "
            f"{stats['hit_rate']:.2%} hit rate, "
            f"{stats['cache_size']}/{stats['max_cache_size']} items"
        )

    def reset_cache_stats(self):
        """Reset cache statistics counters."""
        self._cache_hits = 0
        self._cache_misses = 0
        logger.debug("Cache statistics reset")


def create_cached_indicator_storage(
    session: Session, cache_size: int = 1000, cache_ttl_seconds: int = 3600
) -> CachedIndicatorStorageService:
    """Factory function to create cached indicator storage service.

    Args:
        session: SQLAlchemy database session
        cache_size: Maximum number of cached items
        cache_ttl_seconds: Cache TTL in seconds

    Returns:
        CachedIndicatorStorageService instance
    """
    return CachedIndicatorStorageService(
        session=session, cache_size=cache_size, cache_ttl_seconds=cache_ttl_seconds
    )
