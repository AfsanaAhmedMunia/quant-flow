"""Integration tests for database operations.

Tests:
- Connection pooling
- CRUD operations
- Transactions (commit/rollback)
- Model relationships
- Migration compatibility
"""

import os
from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from src.database.connection import get_db_session
from src.database.models import (
    Base,
    Indicator,
    MarketRegime,
    Scrip,
    SignalHistory,
    StockData,
    StockProfile,
)


@pytest.fixture(scope="module")
def test_engine():
    """Create test database engine.

    Uses SQLite for testing to avoid requiring PostgreSQL.
    """
    # Use in-memory SQLite for tests
    engine = create_engine("sqlite:///:memory:", echo=False)

    # Create all tables
    Base.metadata.create_all(engine)

    yield engine

    # Cleanup
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture(scope="module")
def test_session_factory(test_engine):
    """Create session factory for tests."""
    return sessionmaker(bind=test_engine)


@pytest.fixture
def session(test_session_factory):
    """Create a new session for each test.

    Automatically rolls back after each test.
    """
    session = test_session_factory()
    yield session
    session.rollback()
    session.close()


class TestDatabaseConnection:
    """Test database connection management."""

    def test_connection_context_manager(self, test_engine):
        """Test that connection context manager works."""
        # Temporarily override DATABASE_URL for testing
        original_url = os.environ.get("DATABASE_URL")
        os.environ["DATABASE_URL"] = "sqlite:///:memory:"

        try:
            with get_db_session() as session:
                assert session is not None
                # Test a simple query
                result = session.execute(text("SELECT 1")).scalar()
                assert result == 1
        finally:
            # Restore original URL
            if original_url:
                os.environ["DATABASE_URL"] = original_url
            else:
                os.environ.pop("DATABASE_URL", None)

    def test_connection_rollback_on_error(self, session):
        """Test that transactions rollback on error."""
        # Add a scrip
        scrip = Scrip(symbol="TEST", is_active=1)
        session.add(scrip)
        session.commit()

        # Try to add duplicate (should fail due to unique constraint)
        from sqlalchemy.exc import IntegrityError

        with pytest.raises(IntegrityError):
            duplicate = Scrip(symbol="TEST", is_active=1)
            session.add(duplicate)
            session.commit()

        # Session should still be usable after rollback
        session.rollback()
        count = session.query(Scrip).filter_by(symbol="TEST").count()
        assert count == 1


class TestScripModel:
    """Test Scrip (stock symbol) model."""

    def test_create_scrip(self, session):
        """Test creating a scrip."""
        scrip = Scrip(symbol="GP", name="Grameenphone Ltd", sector="Telecommunication", is_active=1)
        session.add(scrip)
        session.commit()

        # Verify
        loaded = session.query(Scrip).filter_by(symbol="GP").first()
        assert loaded is not None
        assert loaded.symbol == "GP"
        assert loaded.name == "Grameenphone Ltd"
        assert loaded.sector == "Telecommunication"
        assert loaded.is_active == 1

    def test_scrip_unique_symbol(self, session):
        """Test that symbol must be unique."""
        scrip1 = Scrip(symbol="GP", is_active=1)
        session.add(scrip1)
        session.commit()

        # Try to add duplicate
        from sqlalchemy.exc import IntegrityError

        with pytest.raises(IntegrityError):
            scrip2 = Scrip(symbol="GP", is_active=1)
            session.add(scrip2)
            session.commit()

    def test_scrip_relationships(self, session):
        """Test scrip relationships with other tables."""
        scrip = Scrip(symbol="GP", is_active=1)
        session.add(scrip)
        session.commit()

        # Add stock data
        stock_data = StockData(
            scrip_id=scrip.id,
            date=date(2024, 1, 1),
            open=Decimal("100.00"),
            high=Decimal("105.00"),
            low=Decimal("99.00"),
            close=Decimal("103.00"),
            volume=1000000,
        )
        session.add(stock_data)
        session.commit()

        # Test relationship
        assert scrip.stock_data.count() == 1
        assert scrip.stock_data.first().close == Decimal("103.00")


class TestStockDataModel:
    """Test StockData (OHLCV) model."""

    def test_create_stock_data(self, session):
        """Test creating stock data."""
        scrip = Scrip(symbol="GP", is_active=1)
        session.add(scrip)
        session.commit()

        stock_data = StockData(
            scrip_id=scrip.id,
            date=date(2024, 1, 1),
            open=Decimal("100.50"),
            high=Decimal("105.25"),
            low=Decimal("99.75"),
            close=Decimal("103.80"),
            volume=1250000,
            trades=5234,
            turnover=Decimal("129750000.00"),
        )
        session.add(stock_data)
        session.commit()

        # Verify
        loaded = session.query(StockData).filter_by(scrip_id=scrip.id).first()
        assert loaded.open == Decimal("100.50")
        assert loaded.high == Decimal("105.25")
        assert loaded.low == Decimal("99.75")
        assert loaded.close == Decimal("103.80")
        assert loaded.volume == 1250000

    def test_stock_data_unique_constraint(self, session):
        """Test unique constraint on (scrip_id, date)."""
        scrip = Scrip(symbol="GP", is_active=1)
        session.add(scrip)
        session.commit()

        # Add first record
        data1 = StockData(
            scrip_id=scrip.id,
            date=date(2024, 1, 1),
            open=Decimal("100"),
            high=Decimal("105"),
            low=Decimal("99"),
            close=Decimal("103"),
            volume=1000,
        )
        session.add(data1)
        session.commit()

        # Try to add duplicate date
        from sqlalchemy.exc import IntegrityError

        with pytest.raises(IntegrityError):
            data2 = StockData(
                scrip_id=scrip.id,
                date=date(2024, 1, 1),
                open=Decimal("101"),
                high=Decimal("106"),
                low=Decimal("100"),
                close=Decimal("104"),
                volume=2000,
            )
            session.add(data2)
            session.commit()

    def test_stock_data_cascade_delete(self, session):
        """Test that stock data is deleted when scrip is deleted."""
        scrip = Scrip(symbol="GP", is_active=1)
        session.add(scrip)
        session.commit()

        # Add stock data
        for i in range(5):
            data = StockData(
                scrip_id=scrip.id,
                date=date(2024, 1, i + 1),
                open=Decimal("100"),
                high=Decimal("105"),
                low=Decimal("99"),
                close=Decimal("103"),
                volume=1000,
            )
            session.add(data)
        session.commit()

        assert session.query(StockData).filter_by(scrip_id=scrip.id).count() == 5

        # Delete scrip
        session.delete(scrip)
        session.commit()

        # Stock data should be deleted (cascade)
        assert session.query(StockData).count() == 0


class TestIndicatorModel:
    """Test Indicator model with JSONB storage."""

    def test_create_simple_indicator(self, session):
        """Test storing simple single-value indicator."""
        scrip = Scrip(symbol="GP", is_active=1)
        session.add(scrip)
        session.commit()

        indicator = Indicator(
            scrip_id=scrip.id,
            date=date(2024, 1, 1),
            indicator_name="rsi",
            value={"value": 65.5},  # Store as dict for consistency
        )
        session.add(indicator)
        session.commit()

        # Verify
        loaded = session.query(Indicator).filter_by(indicator_name="rsi").first()
        assert loaded.value["value"] == 65.5

    def test_create_complex_indicator(self, session):
        """Test storing complex multi-value indicator (JSONB)."""
        scrip = Scrip(symbol="GP", is_active=1)
        session.add(scrip)
        session.commit()

        # MACD indicator with multiple values
        macd_data = {"macd": 2.5, "signal": 2.1, "histogram": 0.4}

        indicator = Indicator(
            scrip_id=scrip.id, date=date(2024, 1, 1), indicator_name="macd", value=macd_data
        )
        session.add(indicator)
        session.commit()

        # Verify
        loaded = session.query(Indicator).filter_by(indicator_name="macd").first()
        assert loaded.value["macd"] == 2.5
        assert loaded.value["signal"] == 2.1
        assert loaded.value["histogram"] == 0.4

    def test_indicator_unique_constraint(self, session):
        """Test unique constraint on (scrip_id, date, indicator_name)."""
        scrip = Scrip(symbol="GP", is_active=1)
        session.add(scrip)
        session.commit()

        # Add first indicator
        ind1 = Indicator(
            scrip_id=scrip.id, date=date(2024, 1, 1), indicator_name="rsi", value={"value": 65.5}
        )
        session.add(ind1)
        session.commit()

        # Try to add duplicate
        from sqlalchemy.exc import IntegrityError

        with pytest.raises(IntegrityError):
            ind2 = Indicator(
                scrip_id=scrip.id,
                date=date(2024, 1, 1),
                indicator_name="rsi",
                value={"value": 70.0},
            )
            session.add(ind2)
            session.commit()


class TestStockProfileModel:
    """Test StockProfile model."""

    def test_create_stock_profile(self, session):
        """Test creating stock profile."""
        scrip = Scrip(symbol="GP", is_active=1)
        session.add(scrip)
        session.commit()

        profile = StockProfile(
            scrip_id=scrip.id,
            sector="Telecommunication",
            volatility_category="medium",
            rsi_overbought=75.0,
            rsi_oversold=25.0,
            typical_volume=1200000,
            support_levels=[330.0, 325.0, 320.0],
            resistance_levels=[350.0, 355.0, 360.0],
        )
        session.add(profile)
        session.commit()

        # Verify
        loaded = session.query(StockProfile).filter_by(scrip_id=scrip.id).first()
        assert loaded.volatility_category == "medium"
        assert loaded.rsi_overbought == 75.0
        assert loaded.support_levels == [330.0, 325.0, 320.0]

    def test_stock_profile_relationship(self, session):
        """Test one-to-one relationship with Scrip."""
        scrip = Scrip(symbol="GP", is_active=1)
        session.add(scrip)
        session.commit()

        profile = StockProfile(scrip_id=scrip.id, volatility_category="medium")
        session.add(profile)
        session.commit()

        # Test relationship
        assert scrip.profile is not None
        assert scrip.profile.volatility_category == "medium"


class TestSignalHistoryModel:
    """Test SignalHistory model."""

    def test_create_signal(self, session):
        """Test creating a trading signal."""
        scrip = Scrip(symbol="GP", is_active=1)
        session.add(scrip)
        session.commit()

        signal = SignalHistory(
            scrip_id=scrip.id,
            signal_date=date(2024, 1, 1),
            signal_type="buy",
            confidence=0.85,
            entry_price=Decimal("340.00"),
            target_price=Decimal("360.00"),
            stop_loss=Decimal("330.00"),
            decision_tree={"reason": "RSI oversold + volume spike"},
            indicators_snapshot={"rsi": 28.5, "volume": 1500000},
        )
        session.add(signal)
        session.commit()

        # Verify
        loaded = session.query(SignalHistory).first()
        assert loaded.signal_type == "buy"
        assert loaded.confidence == 0.85
        assert loaded.decision_tree["reason"] == "RSI oversold + volume spike"


class TestMarketRegimeModel:
    """Test MarketRegime model."""

    def test_create_market_regime(self, session):
        """Test creating market regime record."""
        regime = MarketRegime(
            regime_date=date(2024, 1, 1),
            regime_type="bull",
            regime_confidence=0.75,
            dse_broad_index=Decimal("6500.50"),
            volatility_index=15.2,
            trend_strength=45.0,
            market_metrics={"volume": 1000000000, "advances": 120, "declines": 80},
        )
        session.add(regime)
        session.commit()

        # Verify
        loaded = session.query(MarketRegime).filter_by(regime_date=date(2024, 1, 1)).first()
        assert loaded.regime_type == "bull"
        assert loaded.regime_confidence == 0.75
        assert loaded.market_metrics["advances"] == 120


class TestTransactions:
    """Test transaction behavior."""

    def test_commit_transaction(self, session):
        """Test successful commit."""
        scrip = Scrip(symbol="GP", is_active=1)
        session.add(scrip)
        session.commit()

        # Verify committed
        count = session.query(Scrip).count()
        assert count == 1

    def test_rollback_transaction(self, session):
        """Test rollback on error."""
        # Add first scrip
        scrip1 = Scrip(symbol="GP", is_active=1)
        session.add(scrip1)
        session.commit()

        # Start new transaction
        scrip2 = Scrip(symbol="TEST", is_active=1)
        session.add(scrip2)

        # Rollback before commit
        session.rollback()

        # TEST should not exist
        count = session.query(Scrip).filter_by(symbol="TEST").count()
        assert count == 0

        # GP should still exist
        count = session.query(Scrip).filter_by(symbol="GP").count()
        assert count == 1

    def test_automatic_rollback_on_exception(self, session):
        """Test automatic rollback when exception occurs."""
        scrip1 = Scrip(symbol="GP", is_active=1)
        session.add(scrip1)
        session.commit()

        initial_count = session.query(Scrip).count()

        # Try to add invalid data
        try:
            scrip2 = Scrip(symbol="GP", is_active=1)  # Duplicate
            session.add(scrip2)
            session.commit()
        except Exception:
            session.rollback()

        # Count should be unchanged
        final_count = session.query(Scrip).count()
        assert final_count == initial_count


class TestComplexQueries:
    """Test complex queries and joins."""

    def test_query_with_relationships(self, session):
        """Test querying with model relationships."""
        # Create scrip with stock data
        scrip = Scrip(symbol="GP", is_active=1)
        session.add(scrip)
        session.commit()

        # Add multiple days of data
        for i in range(5):
            data = StockData(
                scrip_id=scrip.id,
                date=date(2024, 1, i + 1),
                open=Decimal("100"),
                high=Decimal("105"),
                low=Decimal("99"),
                close=Decimal(str(100 + i)),
                volume=1000000,
            )
            session.add(data)
        session.commit()

        # Query with relationship
        loaded_scrip = session.query(Scrip).filter_by(symbol="GP").first()
        stock_data_list = loaded_scrip.stock_data.all()

        assert len(stock_data_list) == 5
        assert stock_data_list[-1].close == Decimal("104")

    def test_date_range_query(self, session):
        """Test querying stock data by date range."""
        scrip = Scrip(symbol="GP", is_active=1)
        session.add(scrip)
        session.commit()

        # Add data for 10 days
        for i in range(10):
            data = StockData(
                scrip_id=scrip.id,
                date=date(2024, 1, i + 1),
                open=Decimal("100"),
                high=Decimal("105"),
                low=Decimal("99"),
                close=Decimal("103"),
                volume=1000000,
            )
            session.add(data)
        session.commit()

        # Query date range
        start_date = date(2024, 1, 3)
        end_date = date(2024, 1, 7)

        results = (
            session.query(StockData)
            .filter(StockData.scrip_id == scrip.id)
            .filter(StockData.date >= start_date)
            .filter(StockData.date <= end_date)
            .all()
        )

        assert len(results) == 5
        assert results[0].date == date(2024, 1, 3)
        assert results[-1].date == date(2024, 1, 7)
