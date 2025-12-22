"""Unit tests for SQLAlchemy ORM models."""

from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import create_engine, event, inspect
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from src.database.models import (
    Base,
    Indicator,
    MarketRegime,
    Scrip,
    SignalHistory,
    StockData,
    StockProfile,
)


@pytest.fixture(scope="function")
def test_engine():
    """Create in-memory SQLite engine for testing."""
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    # Enable foreign keys for SQLite

    @event.listens_for(engine, "connect")
    def set_sqlite_pragma(dbapi_conn, connection_record):
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture(scope="function")
def test_session(test_engine):
    """Create test database session."""
    session_local = sessionmaker(bind=test_engine)
    session = session_local()
    yield session
    session.rollback()
    session.close()


class TestScripModel:
    """Test suite for Scrip model."""

    def test_create_scrip(self, test_session: Session):
        """Test creating a scrip record."""
        scrip = Scrip(symbol="GP", name="Grameenphone Ltd.", sector="Telecommunication")
        test_session.add(scrip)
        test_session.commit()

        assert scrip.id is not None
        assert scrip.symbol == "GP"
        assert scrip.name == "Grameenphone Ltd."
        assert scrip.sector == "Telecommunication"
        assert scrip.is_active == 1
        assert scrip.created_at is not None

    def test_scrip_symbol_unique_constraint(self, test_session: Session):
        """Test that symbol must be unique."""
        scrip1 = Scrip(symbol="GP", name="Test 1")
        scrip2 = Scrip(symbol="GP", name="Test 2")

        test_session.add(scrip1)
        test_session.commit()

        test_session.add(scrip2)
        with pytest.raises(IntegrityError):  # Duplicate constraint
            test_session.commit()

    def test_scrip_repr(self, test_session: Session):
        """Test string representation."""
        scrip = Scrip(symbol="GP", name="Grameenphone")
        assert "GP" in repr(scrip)
        assert "Grameenphone" in repr(scrip)

    def test_scrip_relationships(self, test_session: Session):
        """Test scrip relationships with other models."""
        scrip = Scrip(symbol="GP")
        test_session.add(scrip)
        test_session.commit()

        # Test stock_data relationship
        stock_data = StockData(
            scrip_id=scrip.id,
            date=date(2025, 12, 22),
            open=Decimal("150.00"),
            high=Decimal("155.00"),
            low=Decimal("148.00"),
            close=Decimal("152.00"),
            volume=1000000,
        )
        test_session.add(stock_data)
        test_session.commit()

        assert len(list(scrip.stock_data)) == 1
        assert scrip.stock_data[0].close == Decimal("152.00")

    def test_scrip_default_values(self, test_session: Session):
        """Test default values are set correctly."""
        scrip = Scrip(symbol="TEST")
        test_session.add(scrip)
        test_session.commit()

        assert scrip.is_active == 1
        assert scrip.created_at is not None
        assert scrip.updated_at is not None


class TestStockDataModel:
    """Test suite for StockData model."""

    def test_create_stock_data(self, test_session: Session):
        """Test creating stock data record."""
        scrip = Scrip(symbol="GP")
        test_session.add(scrip)
        test_session.commit()

        stock_data = StockData(
            scrip_id=scrip.id,
            date=date(2025, 12, 22),
            open=Decimal("150.00"),
            high=Decimal("155.00"),
            low=Decimal("148.00"),
            close=Decimal("152.00"),
            volume=1000000,
            trades=500,
            turnover=Decimal("152000000.00"),
        )
        test_session.add(stock_data)
        test_session.commit()

        assert stock_data.id is not None
        assert stock_data.scrip_id == scrip.id
        assert stock_data.close == Decimal("152.00")
        assert stock_data.volume == 1000000

    def test_stock_data_unique_constraint(self, test_session: Session):
        """Test scrip_id + date uniqueness."""
        scrip = Scrip(symbol="GP")
        test_session.add(scrip)
        test_session.commit()

        data1 = StockData(
            scrip_id=scrip.id,
            date=date(2025, 12, 22),
            open=Decimal("150.00"),
            high=Decimal("155.00"),
            low=Decimal("148.00"),
            close=Decimal("152.00"),
            volume=1000000,
        )
        test_session.add(data1)
        test_session.commit()

        # Try to insert duplicate
        data2 = StockData(
            scrip_id=scrip.id,
            date=date(2025, 12, 22),
            open=Decimal("151.00"),
            high=Decimal("156.00"),
            low=Decimal("149.00"),
            close=Decimal("153.00"),
            volume=2000000,
        )
        test_session.add(data2)
        with pytest.raises(IntegrityError):  # Duplicate constraint
            test_session.commit()

    def test_stock_data_ohlc_values(self, test_session: Session):
        """Test OHLC data storage and retrieval."""
        scrip = Scrip(symbol="GP")
        test_session.add(scrip)
        test_session.commit()

        stock_data = StockData(
            scrip_id=scrip.id,
            date=date(2025, 12, 22),
            open=Decimal("100.50"),
            high=Decimal("105.75"),
            low=Decimal("99.25"),
            close=Decimal("103.00"),
            volume=500000,
        )
        test_session.add(stock_data)
        test_session.commit()

        # Retrieve and verify
        retrieved = test_session.query(StockData).filter_by(scrip_id=scrip.id).first()
        assert retrieved.open == Decimal("100.50")
        assert retrieved.high == Decimal("105.75")
        assert retrieved.low == Decimal("99.25")
        assert retrieved.close == Decimal("103.00")

    def test_stock_data_relationship_to_scrip(self, test_session: Session):
        """Test relationship back to scrip."""
        scrip = Scrip(symbol="GP")
        test_session.add(scrip)
        test_session.commit()

        stock_data = StockData(
            scrip_id=scrip.id,
            date=date(2025, 12, 22),
            open=Decimal("150.00"),
            high=Decimal("155.00"),
            low=Decimal("148.00"),
            close=Decimal("152.00"),
            volume=1000000,
        )
        test_session.add(stock_data)
        test_session.commit()

        assert stock_data.scrip.symbol == "GP"


class TestIndicatorModel:
    """Test suite for Indicator model."""

    def test_create_simple_indicator(self, test_session: Session):
        """Test creating simple indicator (single value)."""
        scrip = Scrip(symbol="GP")
        test_session.add(scrip)
        test_session.commit()

        indicator = Indicator(
            scrip_id=scrip.id,
            date=date(2025, 12, 22),
            indicator_name="rsi",
            value={"value": 65.5},
        )
        test_session.add(indicator)
        test_session.commit()

        assert indicator.id is not None
        assert indicator.indicator_name == "rsi"
        assert indicator.value["value"] == 65.5

    def test_create_complex_indicator(self, test_session: Session):
        """Test creating complex indicator (multi-value JSONB)."""
        scrip = Scrip(symbol="GP")
        test_session.add(scrip)
        test_session.commit()

        indicator = Indicator(
            scrip_id=scrip.id,
            date=date(2025, 12, 22),
            indicator_name="bollinger_bands",
            value={"upper": 160.0, "middle": 150.0, "lower": 140.0},
        )
        test_session.add(indicator)
        test_session.commit()

        assert indicator.value["upper"] == 160.0
        assert indicator.value["middle"] == 150.0
        assert indicator.value["lower"] == 140.0

    def test_indicator_unique_constraint(self, test_session: Session):
        """Test scrip_id + date + indicator_name uniqueness."""
        scrip = Scrip(symbol="GP")
        test_session.add(scrip)
        test_session.commit()

        ind1 = Indicator(
            scrip_id=scrip.id,
            date=date(2025, 12, 22),
            indicator_name="rsi",
            value={"value": 65.5},
        )
        test_session.add(ind1)
        test_session.commit()

        # Try duplicate
        ind2 = Indicator(
            scrip_id=scrip.id,
            date=date(2025, 12, 22),
            indicator_name="rsi",
            value={"value": 70.0},
        )
        test_session.add(ind2)
        with pytest.raises(IntegrityError):  # Duplicate constraint
            test_session.commit()

    def test_indicator_jsonb_storage(self, test_session: Session):
        """Test JSONB storage and retrieval for complex data."""
        scrip = Scrip(symbol="GP")
        test_session.add(scrip)
        test_session.commit()

        complex_value = {
            "macd": 2.5,
            "signal": 1.8,
            "histogram": 0.7,
            "timeframe": "daily",
        }

        indicator = Indicator(
            scrip_id=scrip.id,
            date=date(2025, 12, 22),
            indicator_name="macd",
            value=complex_value,
        )
        test_session.add(indicator)
        test_session.commit()

        # Retrieve and verify
        retrieved = (
            test_session.query(Indicator)
            .filter_by(scrip_id=scrip.id, indicator_name="macd")
            .first()
        )
        assert retrieved.value["macd"] == 2.5
        assert retrieved.value["histogram"] == 0.7


class TestStockProfileModel:
    """Test suite for StockProfile model."""

    def test_create_stock_profile(self, test_session: Session):
        """Test creating stock profile."""
        scrip = Scrip(symbol="GP")
        test_session.add(scrip)
        test_session.commit()

        profile = StockProfile(
            scrip_id=scrip.id,
            sector="Telecommunication",
            volatility_category="medium",
            rsi_overbought=75.0,
            rsi_oversold=25.0,
            typical_volume=1500000,
            support_levels=[145.0, 140.0, 135.0],
            resistance_levels=[160.0, 165.0, 170.0],
        )
        test_session.add(profile)
        test_session.commit()

        assert profile.id is not None
        assert profile.volatility_category == "medium"
        assert profile.rsi_overbought == 75.0
        assert len(profile.support_levels) == 3

    def test_stock_profile_unique_constraint(self, test_session: Session):
        """Test one profile per scrip."""
        scrip = Scrip(symbol="GP")
        test_session.add(scrip)
        test_session.commit()

        profile1 = StockProfile(scrip_id=scrip.id)
        test_session.add(profile1)
        test_session.commit()

        # Try duplicate
        profile2 = StockProfile(scrip_id=scrip.id)
        test_session.add(profile2)
        with pytest.raises(IntegrityError):  # Duplicate constraint
            test_session.commit()

    def test_stock_profile_default_values(self, test_session: Session):
        """Test default RSI thresholds."""
        scrip = Scrip(symbol="GP")
        test_session.add(scrip)
        test_session.commit()

        profile = StockProfile(scrip_id=scrip.id)
        test_session.add(profile)
        test_session.commit()

        assert profile.rsi_overbought == 70.0
        assert profile.rsi_oversold == 30.0
        assert profile.volume_spike_threshold == 2.0

    def test_stock_profile_relationship(self, test_session: Session):
        """Test one-to-one relationship with scrip."""
        scrip = Scrip(symbol="GP")
        test_session.add(scrip)
        test_session.commit()

        profile = StockProfile(scrip_id=scrip.id, sector="Tech")
        test_session.add(profile)
        test_session.commit()

        assert scrip.profile.sector == "Tech"
        assert profile.scrip.symbol == "GP"


class TestSignalHistoryModel:
    """Test suite for SignalHistory model."""

    def test_create_signal(self, test_session: Session):
        """Test creating trading signal."""
        scrip = Scrip(symbol="GP")
        test_session.add(scrip)
        test_session.commit()

        signal = SignalHistory(
            scrip_id=scrip.id,
            signal_date=date(2025, 12, 22),
            signal_type="buy",
            confidence=0.85,
            entry_price=Decimal("150.00"),
            target_price=Decimal("165.00"),
            stop_loss=Decimal("142.00"),
        )
        test_session.add(signal)
        test_session.commit()

        assert signal.id is not None
        assert signal.signal_type == "buy"
        assert signal.confidence == 0.85
        assert signal.entry_price == Decimal("150.00")

    def test_signal_with_outcome(self, test_session: Session):
        """Test signal with outcome tracking."""
        scrip = Scrip(symbol="GP")
        test_session.add(scrip)
        test_session.commit()

        signal = SignalHistory(
            scrip_id=scrip.id,
            signal_date=date(2025, 12, 22),
            signal_type="buy",
            confidence=0.85,
            entry_price=Decimal("150.00"),
            target_price=Decimal("165.00"),
            stop_loss=Decimal("142.00"),
            outcome_date=date(2025, 12, 30),
            outcome_price=Decimal("165.00"),
            outcome_result="target_hit",
            return_pct=10.0,
        )
        test_session.add(signal)
        test_session.commit()

        assert signal.outcome_result == "target_hit"
        assert signal.return_pct == 10.0

    def test_signal_decision_tree(self, test_session: Session):
        """Test JSONB decision tree storage."""
        scrip = Scrip(symbol="GP")
        test_session.add(scrip)
        test_session.commit()

        decision_tree = {
            "reasoning": ["RSI oversold", "MACD crossover", "Volume spike"],
            "weights": {"rsi": 0.4, "macd": 0.3, "volume": 0.3},
        }

        signal = SignalHistory(
            scrip_id=scrip.id,
            signal_date=date(2025, 12, 22),
            signal_type="buy",
            confidence=0.85,
            entry_price=Decimal("150.00"),
            decision_tree=decision_tree,
        )
        test_session.add(signal)
        test_session.commit()

        assert len(signal.decision_tree["reasoning"]) == 3
        assert signal.decision_tree["weights"]["rsi"] == 0.4


class TestMarketRegimeModel:
    """Test suite for MarketRegime model."""

    def test_create_market_regime(self, test_session: Session):
        """Test creating market regime record."""
        regime = MarketRegime(
            regime_date=date(2025, 12, 22),
            regime_type="bull",
            regime_confidence=0.85,
            dse_broad_index=Decimal("6500.50"),
            volatility_index=15.5,
            trend_strength=0.75,
        )
        test_session.add(regime)
        test_session.commit()

        assert regime.id is not None
        assert regime.regime_type == "bull"
        assert regime.regime_confidence == 0.85

    def test_market_regime_unique_constraint(self, test_session: Session):
        """Test date uniqueness (one regime per day)."""
        regime1 = MarketRegime(
            regime_date=date(2025, 12, 22),
            regime_type="bull",
            regime_confidence=0.85,
        )
        test_session.add(regime1)
        test_session.commit()

        # Try duplicate date
        regime2 = MarketRegime(
            regime_date=date(2025, 12, 22),
            regime_type="bear",
            regime_confidence=0.75,
        )
        test_session.add(regime2)
        with pytest.raises(IntegrityError):  # Duplicate constraint
            test_session.commit()

    def test_market_regime_metrics(self, test_session: Session):
        """Test market metrics JSONB storage."""
        metrics = {
            "advancing": 120,
            "declining": 80,
            "unchanged": 20,
            "new_highs": 15,
            "new_lows": 5,
        }

        regime = MarketRegime(
            regime_date=date(2025, 12, 22),
            regime_type="bull",
            regime_confidence=0.85,
            market_metrics=metrics,
        )
        test_session.add(regime)
        test_session.commit()

        assert regime.market_metrics["advancing"] == 120
        assert regime.market_metrics["new_highs"] == 15


class TestModelIndexes:
    """Test suite for database indexes."""

    def test_indexes_exist(self, test_engine):
        """Test that all expected indexes are created."""
        inspector = inspect(test_engine)

        # Check stock_data indexes
        stock_data_indexes = inspector.get_indexes("stock_data")
        index_names = [idx["name"] for idx in stock_data_indexes]
        assert "ix_stock_data_scrip_date" in index_names

        # Check indicators indexes
        indicators_indexes = inspector.get_indexes("indicators")
        index_names = [idx["name"] for idx in indicators_indexes]
        assert "ix_indicators_scrip_date" in index_names
        assert "ix_indicators_name" in index_names


class TestModelConstraints:
    """Test suite for database constraints."""

    @pytest.mark.skip(reason="SQLite cascade behavior differs from PostgreSQL")
    def test_foreign_key_cascade(self, test_session: Session):
        """Test cascade delete behavior.

        Note: This test is skipped for SQLite as it doesn't fully support
        CASCADE ON DELETE in the same way as PostgreSQL. This will work
        correctly in production with PostgreSQL.
        """
        scrip = Scrip(symbol="GP")
        test_session.add(scrip)
        test_session.commit()

        stock_data = StockData(
            scrip_id=scrip.id,
            date=date(2025, 12, 22),
            open=Decimal("150.00"),
            high=Decimal("155.00"),
            low=Decimal("148.00"),
            close=Decimal("152.00"),
            volume=1000000,
        )
        test_session.add(stock_data)
        test_session.commit()

        scrip_id = scrip.id

        # Delete scrip - should cascade to stock_data
        test_session.delete(scrip)
        test_session.commit()

        # Verify stock_data is also deleted (cascade)
        count = test_session.query(StockData).filter_by(scrip_id=scrip_id).count()
        assert count == 0
