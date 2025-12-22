"""SQLAlchemy ORM models for quant-flow database schema.

Models:
- Scrip: Stock ticker master list
- StockData: Daily OHLCV time series
- Indicator: Daily technical indicator snapshots
- StockProfile: Stock-specific calibration data
- SignalHistory: Generated trading signals with outcomes
- MarketRegime: Daily market regime classification
"""

from datetime import datetime

from sqlalchemy import (
    JSON,
    BigInteger,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()

# Use JSONB for PostgreSQL, JSON for other databases (like SQLite)
JSONType = JSONB().with_variant(JSON(), "sqlite")


class Scrip(Base):
    """Stock ticker master list.

    Stores all DSE (Dhaka Stock Exchange) stock symbols.
    """

    __tablename__ = "scrips"

    id = Column(Integer, primary_key=True, autoincrement=True)
    symbol = Column(String(20), unique=True, nullable=False, index=True)
    name = Column(String(200), nullable=True)
    sector = Column(String(100), nullable=True)
    is_active = Column(Integer, default=1, nullable=False)  # 1=active, 0=delisted
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    stock_data = relationship("StockData", back_populates="scrip", lazy="dynamic")
    indicators = relationship("Indicator", back_populates="scrip", lazy="dynamic")
    profile = relationship("StockProfile", back_populates="scrip", uselist=False)
    signals = relationship("SignalHistory", back_populates="scrip", lazy="dynamic")

    def __repr__(self) -> str:
        return f"<Scrip(symbol='{self.symbol}', name='{self.name}')>"


class StockData(Base):
    """Daily OHLCV stock price data.

    Time series data for all stocks.
    """

    __tablename__ = "stock_data"
    __table_args__ = (
        UniqueConstraint("scrip_id", "date", name="uq_stock_data_scrip_date"),
        Index("ix_stock_data_scrip_date", "scrip_id", "date"),
    )

    id = Column(
        BigInteger().with_variant(Integer(), "sqlite"), primary_key=True, autoincrement=True
    )
    scrip_id = Column(Integer, ForeignKey("scrips.id", ondelete="CASCADE"), nullable=False)
    date = Column(Date, nullable=False, index=True)

    # OHLCV data
    open = Column(Numeric(12, 2), nullable=False)
    high = Column(Numeric(12, 2), nullable=False)
    low = Column(Numeric(12, 2), nullable=False)
    close = Column(Numeric(12, 2), nullable=False)
    volume = Column(BigInteger, nullable=False, default=0)

    # Additional data
    adjusted_close = Column(Numeric(12, 2), nullable=True)
    trades = Column(Integer, nullable=True)  # Number of trades
    turnover = Column(Numeric(18, 2), nullable=True)  # Total trade value

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    scrip = relationship("Scrip", back_populates="stock_data")

    def __repr__(self) -> str:
        return f"<StockData(scrip_id={self.scrip_id}, date={self.date}, close={self.close})>"


class Indicator(Base):
    """Daily technical indicator snapshots.

    Stores calculated indicators for each stock/date.
    Uses JSONB for flexible storage of complex multi-value indicators.
    """

    __tablename__ = "indicators"
    __table_args__ = (
        UniqueConstraint("scrip_id", "date", "indicator_name", name="uq_indicator_scrip_date_name"),
        Index("ix_indicators_scrip_date", "scrip_id", "date"),
        Index("ix_indicators_name", "indicator_name"),
    )

    id = Column(
        BigInteger().with_variant(Integer(), "sqlite"), primary_key=True, autoincrement=True
    )
    scrip_id = Column(Integer, ForeignKey("scrips.id", ondelete="CASCADE"), nullable=False)
    date = Column(Date, nullable=False, index=True)
    indicator_name = Column(String(50), nullable=False)  # rsi, macd, sma_20, etc.

    # Value storage (supports both simple and complex indicators)
    value = Column(JSONType, nullable=False)  # Single value or dict for complex indicators

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    scrip = relationship("Scrip", back_populates="indicators")

    def __repr__(self) -> str:
        return (
            f"<Indicator(scrip_id={self.scrip_id}, date={self.date}, name='{self.indicator_name}')>"
        )


class StockProfile(Base):
    """Stock-specific calibration and profile data.

    Stores calibrated parameters and characteristics for each stock.
    """

    __tablename__ = "stock_profiles"

    id = Column(Integer, primary_key=True, autoincrement=True)
    scrip_id = Column(
        Integer, ForeignKey("scrips.id", ondelete="CASCADE"), unique=True, nullable=False
    )

    # Classification
    sector = Column(String(100), nullable=True)
    volatility_category = Column(String(20), nullable=True)  # low, medium, high, extreme

    # Calibrated RSI thresholds
    rsi_overbought = Column(Float, default=70.0, nullable=False)
    rsi_oversold = Column(Float, default=30.0, nullable=False)

    # Volume analysis
    typical_volume = Column(BigInteger, nullable=True)  # Average daily volume
    volume_spike_threshold = Column(Float, default=2.0, nullable=False)  # Multiple of typical

    # Price levels (JSONB for flexibility)
    support_levels = Column(JSONType, nullable=True)  # List of support prices
    resistance_levels = Column(JSONType, nullable=True)  # List of resistance prices

    # Calibration metadata
    last_calibrated_at = Column(DateTime, nullable=True)
    calibration_period_days = Column(
        Integer, default=365, nullable=False
    )  # Days used for calibration

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    scrip = relationship("Scrip", back_populates="profile")

    def __repr__(self) -> str:
        return f"<StockProfile(scrip_id={self.scrip_id}, volatility='{self.volatility_category}')>"


class SignalHistory(Base):
    """Trading signal history with outcomes and exit tracking.

    Tracks all generated signals for backtesting and performance analysis.
    Includes exit signal tracking for position lifecycle management.
    """

    __tablename__ = "signal_history"
    __table_args__ = (Index("ix_signal_history_scrip_date", "scrip_id", "signal_date"),)

    id = Column(
        BigInteger().with_variant(Integer(), "sqlite"), primary_key=True, autoincrement=True
    )
    scrip_id = Column(Integer, ForeignKey("scrips.id", ondelete="CASCADE"), nullable=False)

    # Signal details
    signal_date = Column(Date, nullable=False, index=True)
    signal_type = Column(String(20), nullable=False)  # buy, sell, hold, strong_buy, strong_sell
    confidence = Column(Float, nullable=False)  # 0.0-1.0

    # Entry parameters
    entry_price = Column(Numeric(12, 2), nullable=False)
    target_price = Column(Numeric(12, 2), nullable=True)
    stop_loss = Column(Numeric(12, 2), nullable=True)

    # Outcome tracking (filled later)
    outcome_date = Column(Date, nullable=True)
    outcome_price = Column(Numeric(12, 2), nullable=True)
    outcome_result = Column(
        String(20), nullable=True
    )  # target_hit, stop_loss, expired, manual_exit
    return_pct = Column(Float, nullable=True)  # Actual return percentage

    # Exit signal tracking (P4.3.2c)
    exit_signal_date = Column(Date, nullable=True)  # When exit signal generated
    exit_price = Column(Numeric(12, 2), nullable=True)  # Price when exiting
    exit_reason = Column(
        String(50), nullable=True
    )  # rsi_reversal, partial_profit, time_stop, stop_loss_hit, sector_rotation, index_breakdown, flat_price, chandelier_stop
    actual_hold_days = Column(Integer, nullable=True)  # Days held from entry to exit
    exit_confidence = Column(Float, nullable=True)  # Confidence of exit signal (0.0-1.0)
    trailing_stop_price = Column(Numeric(12, 2), nullable=True)  # Chandelier trailing stop price
    highest_high_since_entry = Column(
        Numeric(12, 2), nullable=True
    )  # Highest price since entry (for trailing stop calc)

    # Decision context (JSONB for flexibility)
    decision_tree = Column(JSONType, nullable=True)  # Reasoning chain
    indicators_snapshot = Column(JSONType, nullable=True)  # Indicator values at signal time
    market_regime = Column(String(20), nullable=True)  # bull, bear, sideways, volatile

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    scrip = relationship("Scrip", back_populates="signals")

    def __repr__(self) -> str:
        return f"<SignalHistory(scrip_id={self.scrip_id}, date={self.signal_date}, type='{self.signal_type}')>"


class MarketRegime(Base):
    """Daily market regime classification.

    Tracks overall market conditions for context-aware analysis.
    """

    __tablename__ = "market_regimes"
    __table_args__ = (UniqueConstraint("regime_date", name="uq_market_regime_date"),)

    id = Column(Integer, primary_key=True, autoincrement=True)
    regime_date = Column(Date, unique=True, nullable=False, index=True)

    # Regime classification
    regime_type = Column(String(20), nullable=False)  # bull, bear, sideways, volatile
    regime_confidence = Column(Float, nullable=False)  # 0.0-1.0

    # Market indicators
    dse_broad_index = Column(Numeric(12, 2), nullable=True)  # DSEX or similar
    volatility_index = Column(Float, nullable=True)  # VIX-like measure
    trend_strength = Column(Float, nullable=True)  # ADX or similar

    # Additional context (JSONB for flexibility)
    market_metrics = Column(JSONType, nullable=True)  # Additional metrics

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    def __repr__(self) -> str:
        return f"<MarketRegime(date={self.regime_date}, type='{self.regime_type}')>"
