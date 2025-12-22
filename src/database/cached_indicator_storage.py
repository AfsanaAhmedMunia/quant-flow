"""Cached indicator storage service with LRU cache for performance.

This module wraps the IndicatorStorageService with an LRU cache layer
to improve performance for frequently accessed indicators.

Phase 5 Enhancement: Smart cache invalidation and detailed metrics tracking.
"""

import logging
import time
from collections import defaultdict
from datetime import date
from typing import Any

from cachetools import TTLCache  # type: ignore[import-untyped]
from sqlalchemy.orm import Session

from src.database.indicator_storage import IndicatorStorageService

logger = logging.getLogger(__name__)


class CacheMetrics:
    """Detailed cache performance metrics tracking.

    Phase 5 Enhancement: Per-indicator type and L1/L2 hit rate tracking.
    """

    def __init__(self):
        """Initialize metrics counters."""
        # Overall stats
        self.l1_hits = 0
        self.l1_misses = 0
        self.l2_hits = 0  # Database hits (cache miss but found in DB)
        self.l2_misses = 0  # Not found in DB

        # Per-indicator type stats
        self.hits_by_type: dict[str, int] = defaultdict(int)
        self.misses_by_type: dict[str, int] = defaultdict(int)

        # Eviction tracking
        self.evictions = 0

        # Timing
        self.total_l1_time_ms = 0.0
        self.total_l2_time_ms = 0.0

    def record_l1_hit(self, indicator_type: str, elapsed_ms: float):
        """Record L1 cache hit."""
        self.l1_hits += 1
        self.hits_by_type[indicator_type] += 1
        self.total_l1_time_ms += elapsed_ms

    def record_l1_miss_l2_hit(self, indicator_type: str, elapsed_ms: float):
        """Record L1 miss but L2 hit."""
        self.l1_misses += 1
        self.l2_hits += 1
        self.misses_by_type[indicator_type] += 1
        self.total_l2_time_ms += elapsed_ms

    def record_total_miss(self, indicator_type: str, elapsed_ms: float):
        """Record miss from both L1 and L2."""
        self.l1_misses += 1
        self.l2_misses += 1
        self.misses_by_type[indicator_type] += 1
        self.total_l2_time_ms += elapsed_ms

    def record_eviction(self):
        """Record cache eviction."""
        self.evictions += 1

    def get_l1_hit_rate(self) -> float:
        """Calculate L1 cache hit rate."""
        total = self.l1_hits + self.l1_misses
        return self.l1_hits / total if total > 0 else 0.0

    def get_overall_hit_rate(self) -> float:
        """Calculate overall hit rate (L1 + L2)."""
        total_hits = self.l1_hits + self.l2_hits
        total_queries = self.l1_hits + self.l1_misses
        return total_hits / total_queries if total_queries > 0 else 0.0

    def get_hit_rate_by_type(self) -> dict[str, float]:
        """Calculate hit rate per indicator type."""
        result = {}
        all_types = set(self.hits_by_type.keys()) | set(self.misses_by_type.keys())
        for indicator_type in all_types:
            hits = self.hits_by_type.get(indicator_type, 0)
            misses = self.misses_by_type.get(indicator_type, 0)
            total = hits + misses
            result[indicator_type] = hits / total if total > 0 else 0.0
        return result

    def get_avg_l1_time_ms(self) -> float:
        """Get average L1 query time in ms."""
        return self.total_l1_time_ms / self.l1_hits if self.l1_hits > 0 else 0.0

    def get_avg_l2_time_ms(self) -> float:
        """Get average L2 query time in ms."""
        l2_queries = self.l1_misses
        return self.total_l2_time_ms / l2_queries if l2_queries > 0 else 0.0

    def to_dict(self) -> dict[str, Any]:
        """Convert metrics to dictionary."""
        return {
            "l1_hits": self.l1_hits,
            "l1_misses": self.l1_misses,
            "l2_hits": self.l2_hits,
            "l2_misses": self.l2_misses,
            "l1_hit_rate": self.get_l1_hit_rate(),
            "overall_hit_rate": self.get_overall_hit_rate(),
            "hit_rate_by_type": self.get_hit_rate_by_type(),
            "evictions": self.evictions,
            "avg_l1_time_ms": self.get_avg_l1_time_ms(),
            "avg_l2_time_ms": self.get_avg_l2_time_ms(),
        }

    def reset(self):
        """Reset all metrics."""
        self.l1_hits = 0
        self.l1_misses = 0
        self.l2_hits = 0
        self.l2_misses = 0
        self.hits_by_type.clear()
        self.misses_by_type.clear()
        self.evictions = 0
        self.total_l1_time_ms = 0.0
        self.total_l2_time_ms = 0.0


class CachedIndicatorStorageService(IndicatorStorageService):
    """Indicator storage service with caching layer.

    Extends IndicatorStorageService with:
    - LRU cache for recent indicator queries
    - TTL-based cache expiration (1 hour by default)
    - Smart cache invalidation based on trading day changes
    - Detailed metrics tracking (L1/L2 hit rates, per-indicator type)

    Phase 5 Enhancement: Smart invalidation and detailed metrics.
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

        # Phase 5: Enhanced metrics tracking
        self._metrics = CacheMetrics()

        # Legacy compatibility
        self._cache_hits = 0
        self._cache_misses = 0

        # Track last trading day for smart invalidation
        self._last_trading_day: date | None = None

        # Track cached symbols for targeted invalidation
        self._cached_symbols: set[str] = set()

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
        start_time = time.perf_counter()
        cache_key = self._make_cache_key(symbol, indicator_date, indicator_name)

        # Extract indicator type for metrics
        indicator_type = indicator_name.split("_")[0] if "_" in indicator_name else indicator_name

        # Check L1 cache first
        if cache_key in self._cache:
            elapsed_ms = (time.perf_counter() - start_time) * 1000
            self._cache_hits += 1
            self._metrics.record_l1_hit(indicator_type, elapsed_ms)
            logger.debug(f"L1 Cache HIT: {cache_key} ({elapsed_ms:.2f}ms)")
            cached_value: dict[str, Any] = self._cache[cache_key]
            return cached_value

        # L1 cache miss - query L2 (database)
        self._cache_misses += 1
        logger.debug(f"L1 Cache MISS: {cache_key}")

        value = super().get_indicator(symbol, indicator_date, indicator_name)
        elapsed_ms = (time.perf_counter() - start_time) * 1000

        # Store in L1 cache if found
        if value is not None:
            self._cache[cache_key] = value
            self._cached_symbols.add(symbol)
            self._metrics.record_l1_miss_l2_hit(indicator_type, elapsed_ms)
            logger.debug(f"L2 Cache HIT: {cache_key} ({elapsed_ms:.2f}ms)")
        else:
            self._metrics.record_total_miss(indicator_type, elapsed_ms)
            logger.debug(f"L2 Cache MISS: {cache_key} ({elapsed_ms:.2f}ms)")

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

    def get_detailed_metrics(self) -> dict[str, Any]:
        """Get detailed cache performance metrics.

        Phase 5 Enhancement: Returns comprehensive metrics including
        L1/L2 hit rates, per-indicator type stats, and timing.

        Returns:
            Dict with detailed cache metrics
        """
        basic_stats = self.get_cache_stats()
        detailed = self._metrics.to_dict()

        return {
            **basic_stats,
            **detailed,
            "cached_symbols_count": len(self._cached_symbols),
            "last_trading_day": str(self._last_trading_day) if self._last_trading_day else None,
        }

    def smart_invalidate_for_new_day(self, new_trading_day: date):
        """Smart cache invalidation for new trading day.

        Phase 5 Enhancement: Only invalidates yesterday's TTL entries,
        keeps historical data in cache for incremental updates.

        Args:
            new_trading_day: The new trading day date
        """
        if self._last_trading_day is None:
            self._last_trading_day = new_trading_day
            return

        if new_trading_day > self._last_trading_day:
            # New trading day - invalidate previous day's entries
            yesterday = self._last_trading_day

            keys_to_remove = [k for k in self._cache if f":{yesterday}:" in k]

            evicted = 0
            for key in keys_to_remove:
                self._cache.pop(key, None)
                evicted += 1
                self._metrics.record_eviction()

            self._last_trading_day = new_trading_day

            logger.info(
                f"Smart invalidation: Evicted {evicted} entries for {yesterday}, "
                f"new trading day: {new_trading_day}"
            )

    def invalidate_for_symbol(self, symbol: str):
        """Invalidate all cache entries for a specific symbol.

        Phase 5 Enhancement: Targeted invalidation for stock profile changes.

        Args:
            symbol: Stock ticker symbol to invalidate
        """
        keys_to_remove = [k for k in self._cache if k.startswith(f"{symbol}:")]

        evicted = 0
        for key in keys_to_remove:
            self._cache.pop(key, None)
            evicted += 1
            self._metrics.record_eviction()

        if symbol in self._cached_symbols:
            self._cached_symbols.remove(symbol)

        logger.info(f"Invalidated {evicted} cache entries for symbol: {symbol}")

    def invalidate_for_incremental_update(
        self, symbol: str, indicator_date: date, indicators: dict[str, Any]
    ):
        """Update cache entries for incremental calculation results.

        Phase 5 Enhancement: Instead of invalidating, directly update
        cache with new incremental values for optimal performance.

        Args:
            symbol: Stock ticker symbol
            indicator_date: Date for the indicators
            indicators: Dict of indicator name to new value
        """
        updated = 0
        for indicator_name, value in indicators.items():
            cache_key = self._make_cache_key(symbol, indicator_date, indicator_name)
            self._cache[cache_key] = value
            updated += 1

        self._cached_symbols.add(symbol)
        logger.debug(
            f"Updated {updated} cache entries for {symbol} on {indicator_date} "
            "(incremental update)"
        )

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
