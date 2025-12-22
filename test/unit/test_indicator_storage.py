"""Unit tests for indicator storage services.

Tests both the base IndicatorStorageService and CachedIndicatorStorageService.
"""

from datetime import date

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.database.cached_indicator_storage import CachedIndicatorStorageService
from src.database.indicator_storage import IndicatorStorageService
from src.database.models import Base, Indicator, Scrip


@pytest.fixture(scope="module")
def test_engine():
    """Create test database engine (in-memory SQLite)."""
    engine = create_engine("sqlite:///:memory:", echo=False)
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture(scope="module")
def test_session_factory(test_engine):
    """Create session factory for tests."""
    return sessionmaker(bind=test_engine)


@pytest.fixture
def session(test_session_factory):
    """Create a new session for each test with auto-rollback."""
    session = test_session_factory()
    yield session
    session.rollback()
    session.close()


@pytest.fixture
def sample_scrip(session):
    """Create a sample scrip for testing."""
    scrip = Scrip(symbol="GP", name="Grameenphone Ltd", sector="Telecommunication", is_active=1)
    session.add(scrip)
    session.commit()
    return scrip


@pytest.fixture
def storage_service(session):
    """Create IndicatorStorageService instance."""
    return IndicatorStorageService(session)


@pytest.fixture
def cached_storage_service(session):
    """Create CachedIndicatorStorageService instance."""
    return CachedIndicatorStorageService(session, cache_size=100, cache_ttl_seconds=3600)


class TestIndicatorStorageService:
    """Test base IndicatorStorageService."""

    def test_store_simple_indicator(self, storage_service, sample_scrip):
        """Test storing a simple single-value indicator."""
        result = storage_service.store_indicator(
            symbol="GP", indicator_date=date(2024, 1, 1), indicator_name="rsi", value=65.5
        )

        assert result is True

        # Verify in database
        indicator = (
            storage_service.session.query(Indicator)
            .filter_by(scrip_id=sample_scrip.id, indicator_name="rsi")
            .first()
        )
        assert indicator is not None
        assert indicator.value["value"] == 65.5

    def test_store_complex_indicator(self, storage_service, sample_scrip):
        """Test storing a complex multi-value indicator (JSONB)."""
        macd_value = {"macd": 2.5, "signal": 2.1, "histogram": 0.4}

        result = storage_service.store_indicator(
            symbol="GP", indicator_date=date(2024, 1, 1), indicator_name="macd", value=macd_value
        )

        assert result is True

        # Verify
        indicator = (
            storage_service.session.query(Indicator)
            .filter_by(scrip_id=sample_scrip.id, indicator_name="macd")
            .first()
        )
        assert indicator.value == macd_value

    def test_update_existing_indicator(self, storage_service, sample_scrip):
        """Test updating an existing indicator."""
        # Store initial value
        storage_service.store_indicator("GP", date(2024, 1, 1), "rsi", 65.5)

        # Update with new value
        storage_service.store_indicator("GP", date(2024, 1, 1), "rsi", 70.0)

        # Verify only one record exists with updated value
        count = (
            storage_service.session.query(Indicator)
            .filter_by(scrip_id=sample_scrip.id, date=date(2024, 1, 1), indicator_name="rsi")
            .count()
        )
        assert count == 1

        indicator = (
            storage_service.session.query(Indicator)
            .filter_by(scrip_id=sample_scrip.id, indicator_name="rsi")
            .first()
        )
        assert indicator.value["value"] == 70.0

    def test_store_multiple_indicators(self, storage_service, sample_scrip):
        """Test storing multiple indicators at once."""
        indicators = {
            "rsi": 65.5,
            "macd": {"macd": 2.5, "signal": 2.1, "histogram": 0.4},
            "sma_20": 340.5,
            "ema_50": 338.2,
        }

        count = storage_service.store_indicators("GP", date(2024, 1, 1), indicators)

        assert count == 4

        # Verify all stored
        stored = (
            storage_service.session.query(Indicator)
            .filter_by(scrip_id=sample_scrip.id, date=date(2024, 1, 1))
            .count()
        )
        assert stored == 4

    def test_get_indicator(self, storage_service, sample_scrip):
        """Test retrieving a single indicator."""
        # Store indicator
        storage_service.store_indicator("GP", date(2024, 1, 1), "rsi", 65.5)

        # Retrieve
        value = storage_service.get_indicator("GP", date(2024, 1, 1), "rsi")

        assert value is not None
        assert value["value"] == 65.5

    def test_get_indicator_not_found(self, storage_service, sample_scrip):
        """Test retrieving non-existent indicator returns None."""
        value = storage_service.get_indicator("GP", date(2024, 1, 1), "nonexistent")
        assert value is None

    def test_get_all_indicators(self, storage_service, sample_scrip):
        """Test retrieving all indicators for a date."""
        indicators = {"rsi": 65.5, "macd": {"macd": 2.5, "signal": 2.1}, "sma_20": 340.5}
        storage_service.store_indicators("GP", date(2024, 1, 1), indicators)

        # Retrieve all
        result = storage_service.get_indicators("GP", date(2024, 1, 1))

        assert result is not None
        assert len(result) == 3
        assert "rsi" in result
        assert "macd" in result
        assert result["rsi"]["value"] == 65.5

    def test_get_indicators_range(self, storage_service, sample_scrip):
        """Test retrieving indicators for a date range."""
        # Store indicators for multiple dates
        for i in range(5):
            storage_service.store_indicator("GP", date(2024, 1, i + 1), "rsi", 60.0 + i)

        # Retrieve range
        results = storage_service.get_indicators_range(
            "GP", date(2024, 1, 2), date(2024, 1, 4), "rsi"
        )

        assert len(results) == 3
        assert results[0]["date"] == date(2024, 1, 2)
        assert results[0]["value"]["value"] == 61.0
        assert results[2]["date"] == date(2024, 1, 4)

    def test_get_indicator_series(self, storage_service, sample_scrip):
        """Test getting time series of an indicator."""
        # Store RSI for multiple dates
        for i in range(10):
            storage_service.store_indicator("GP", date(2024, 1, i + 1), "rsi", 50.0 + i * 2)

        # Get series
        series = storage_service.get_indicator_series(
            "GP", "rsi", date(2024, 1, 3), date(2024, 1, 7)
        )

        assert len(series) == 5
        assert series[0] == (date(2024, 1, 3), {"value": 54.0})
        assert series[4] == (date(2024, 1, 7), {"value": 62.0})

    def test_delete_specific_indicator(self, storage_service, sample_scrip):
        """Test deleting a specific indicator."""
        # Store multiple indicators
        indicators = {"rsi": 65.5, "macd": {"macd": 2.5}, "sma_20": 340.5}
        storage_service.store_indicators("GP", date(2024, 1, 1), indicators)

        # Delete only RSI
        count = storage_service.delete_indicators("GP", date(2024, 1, 1), "rsi")

        assert count == 1

        # Verify RSI deleted but others remain
        remaining = storage_service.get_indicators("GP", date(2024, 1, 1))
        assert "rsi" not in remaining
        assert "macd" in remaining
        assert "sma_20" in remaining

    def test_delete_all_indicators_for_date(self, storage_service, sample_scrip):
        """Test deleting all indicators for a date."""
        indicators = {"rsi": 65.5, "macd": {"macd": 2.5}, "sma_20": 340.5}
        storage_service.store_indicators("GP", date(2024, 1, 1), indicators)

        # Delete all
        count = storage_service.delete_indicators("GP", date(2024, 1, 1))

        assert count == 3

        # Verify all deleted
        remaining = storage_service.get_indicators("GP", date(2024, 1, 1))
        assert remaining is None or len(remaining) == 0

    def test_get_latest_indicator_date(self, storage_service, sample_scrip):
        """Test getting the latest date for an indicator."""
        # Store indicators on multiple dates
        dates = [date(2024, 1, 1), date(2024, 1, 5), date(2024, 1, 3)]
        for d in dates:
            storage_service.store_indicator("GP", d, "rsi", 65.5)

        # Get latest
        latest = storage_service.get_latest_indicator_date("GP", "rsi")

        assert latest == date(2024, 1, 5)

    def test_get_available_indicators(self, storage_service, sample_scrip):
        """Test getting list of available indicators for a date."""
        indicators = {"rsi": 65.5, "macd": {"macd": 2.5}, "sma_20": 340.5}
        storage_service.store_indicators("GP", date(2024, 1, 1), indicators)

        # Get available
        available = storage_service.get_available_indicators("GP", date(2024, 1, 1))

        assert len(available) == 3
        assert "rsi" in available
        assert "macd" in available
        assert "sma_20" in available

    def test_invalid_symbol(self, storage_service):
        """Test operations with non-existent symbol."""
        result = storage_service.store_indicator("INVALID", date(2024, 1, 1), "rsi", 65.5)
        assert result is False

        value = storage_service.get_indicator("INVALID", date(2024, 1, 1), "rsi")
        assert value is None


class TestCachedIndicatorStorageService:
    """Test CachedIndicatorStorageService."""

    def test_cache_hit(self, cached_storage_service, sample_scrip):
        """Test that cache returns cached values."""
        # Store indicator
        cached_storage_service.store_indicator("GP", date(2024, 1, 1), "rsi", 65.5)

        # First get (cache miss)
        value1 = cached_storage_service.get_indicator("GP", date(2024, 1, 1), "rsi")
        assert cached_storage_service._cache_misses == 1
        assert cached_storage_service._cache_hits == 0

        # Second get (cache hit)
        value2 = cached_storage_service.get_indicator("GP", date(2024, 1, 1), "rsi")
        assert cached_storage_service._cache_hits == 1
        assert value1 == value2

    def test_cache_invalidation_on_update(self, cached_storage_service, sample_scrip):
        """Test that cache is invalidated when indicator is updated."""
        # Store and cache
        cached_storage_service.store_indicator("GP", date(2024, 1, 1), "rsi", 65.5)
        cached_storage_service.get_indicator("GP", date(2024, 1, 1), "rsi")

        # Update (should invalidate cache)
        cached_storage_service.store_indicator("GP", date(2024, 1, 1), "rsi", 70.0)

        # Get should fetch new value from DB
        value = cached_storage_service.get_indicator("GP", date(2024, 1, 1), "rsi")
        assert value["value"] == 70.0

    def test_cache_invalidation_on_delete(self, cached_storage_service, sample_scrip):
        """Test that cache is invalidated when indicator is deleted."""
        # Store and cache
        cached_storage_service.store_indicator("GP", date(2024, 1, 1), "rsi", 65.5)
        cached_storage_service.get_indicator("GP", date(2024, 1, 1), "rsi")

        # Delete
        cached_storage_service.delete_indicators("GP", date(2024, 1, 1), "rsi")

        # Get should return None
        value = cached_storage_service.get_indicator("GP", date(2024, 1, 1), "rsi")
        assert value is None

    def test_cache_stats(self, cached_storage_service, sample_scrip):
        """Test cache statistics."""
        # Store some indicators
        cached_storage_service.store_indicator("GP", date(2024, 1, 1), "rsi", 65.5)
        cached_storage_service.store_indicator("GP", date(2024, 1, 1), "macd", {"macd": 2.5})

        # Query to generate cache activity
        cached_storage_service.get_indicator("GP", date(2024, 1, 1), "rsi")  # miss
        cached_storage_service.get_indicator("GP", date(2024, 1, 1), "rsi")  # hit
        cached_storage_service.get_indicator("GP", date(2024, 1, 1), "macd")  # miss
        cached_storage_service.get_indicator("GP", date(2024, 1, 1), "macd")  # hit

        # Check stats
        stats = cached_storage_service.get_cache_stats()
        assert stats["hits"] == 2
        assert stats["misses"] == 2
        assert stats["total_queries"] == 4
        assert stats["hit_rate"] == 0.5

    def test_clear_cache(self, cached_storage_service, sample_scrip):
        """Test clearing the cache."""
        # Store and cache
        cached_storage_service.store_indicator("GP", date(2024, 1, 1), "rsi", 65.5)
        cached_storage_service.get_indicator("GP", date(2024, 1, 1), "rsi")

        # Clear cache
        cached_storage_service.clear_cache()

        # Next get should be cache miss
        cached_storage_service.reset_cache_stats()
        cached_storage_service.get_indicator("GP", date(2024, 1, 1), "rsi")
        assert cached_storage_service._cache_misses == 1
        assert cached_storage_service._cache_hits == 0

    def test_get_indicators_caches_individual_values(self, cached_storage_service, sample_scrip):
        """Test that get_indicators caches individual indicator values."""
        indicators = {"rsi": 65.5, "macd": {"macd": 2.5}}
        cached_storage_service.store_indicators("GP", date(2024, 1, 1), indicators)

        # Get all indicators (populates cache)
        cached_storage_service.get_indicators("GP", date(2024, 1, 1))

        # Individual gets should be cache hits
        cached_storage_service.reset_cache_stats()
        cached_storage_service.get_indicator("GP", date(2024, 1, 1), "rsi")
        cached_storage_service.get_indicator("GP", date(2024, 1, 1), "macd")

        assert cached_storage_service._cache_hits == 2
        assert cached_storage_service._cache_misses == 0

    def test_store_indicators_invalidates_cache(self, cached_storage_service, sample_scrip):
        """Test that store_indicators invalidates cache for all stored indicators."""
        # Store and cache
        cached_storage_service.store_indicator("GP", date(2024, 1, 1), "rsi", 65.5)
        cached_storage_service.get_indicator("GP", date(2024, 1, 1), "rsi")

        # Store multiple (should invalidate cache)
        indicators = {"rsi": 70.0, "macd": {"macd": 2.5}}
        cached_storage_service.store_indicators("GP", date(2024, 1, 1), indicators)

        # Get should fetch new values
        value = cached_storage_service.get_indicator("GP", date(2024, 1, 1), "rsi")
        assert value["value"] == 70.0


class TestComplexIndicatorStorage:
    """Test storage of various complex indicator types."""

    def test_store_bollinger_bands(self, storage_service, sample_scrip):
        """Test storing Bollinger Bands (multi-value indicator)."""
        bb_value = {"upper": 350.0, "middle": 340.0, "lower": 330.0}

        storage_service.store_indicator("GP", date(2024, 1, 1), "bollinger_bands", bb_value)

        # Retrieve and verify
        value = storage_service.get_indicator("GP", date(2024, 1, 1), "bollinger_bands")
        assert value == bb_value

    def test_store_moving_averages_dict(self, storage_service, sample_scrip):
        """Test storing multiple moving average timeframes."""
        ma_value = {"5d": 335.0, "20d": 340.0, "50d": 338.0, "200d": 330.0}

        storage_service.store_indicator("GP", date(2024, 1, 1), "sma", ma_value)

        # Retrieve
        value = storage_service.get_indicator("GP", date(2024, 1, 1), "sma")
        assert value["20d"] == 340.0
        assert value["200d"] == 330.0

    def test_store_nested_indicator_data(self, storage_service, sample_scrip):
        """Test storing deeply nested indicator data."""
        complex_value = {
            "signal": "buy",
            "confidence": 0.85,
            "factors": {
                "rsi": {"value": 65.5, "signal": "neutral"},
                "macd": {"histogram": 0.4, "signal": "bullish"},
                "volume": {"ratio": 1.5, "signal": "strong"},
            },
        }

        storage_service.store_indicator("GP", date(2024, 1, 1), "composite_signal", complex_value)

        # Retrieve and verify nested access
        value = storage_service.get_indicator("GP", date(2024, 1, 1), "composite_signal")
        assert value["factors"]["rsi"]["value"] == 65.5
        assert value["factors"]["macd"]["signal"] == "bullish"
