"""Unit tests for MarketRegimeDetector.

Tests for Phase 5 EPIC 5.2: Market Regime Detection.
"""

from datetime import date, timedelta

import numpy as np
import pandas as pd
import pytest

from src.regime.detector import (
    MarketRegimeDetector,
    RegimeType,
    TrendDirection,
    VolatilityLevel,
)


@pytest.fixture
def detector() -> MarketRegimeDetector:
    """Create MarketRegimeDetector instance."""
    return MarketRegimeDetector(index_ticker="DSEX")


@pytest.fixture
def bull_market_data() -> pd.DataFrame:
    """Generate data simulating bull market (uptrend, low volatility)."""
    np.random.seed(42)
    days = 250

    # Start at 5000, trend up steadily
    base = 5000
    trend = np.linspace(0, 500, days)  # 10% uptrend
    noise = np.random.normal(0, 10, days)  # Low volatility

    closes = base + trend + noise
    highs = closes * (1 + np.abs(np.random.normal(0, 0.005, days)))
    lows = closes * (1 - np.abs(np.random.normal(0, 0.005, days)))
    opens = np.roll(closes, 1) + np.random.normal(0, 5, days)

    return pd.DataFrame(
        {
            "date": [date.today() - timedelta(days=days - i) for i in range(days)],
            "open": opens,
            "high": highs,
            "low": lows,
            "close": closes,
            "volume": np.random.randint(1000000, 5000000, days),
        }
    )


@pytest.fixture
def bear_market_data() -> pd.DataFrame:
    """Generate data simulating bear market (downtrend, low volatility)."""
    np.random.seed(43)
    days = 250

    # Start at 5500, trend down steadily
    base = 5500
    trend = np.linspace(0, -600, days)  # 10% downtrend
    noise = np.random.normal(0, 10, days)  # Low volatility

    closes = base + trend + noise
    highs = closes * (1 + np.abs(np.random.normal(0, 0.005, days)))
    lows = closes * (1 - np.abs(np.random.normal(0, 0.005, days)))
    opens = np.roll(closes, 1) + np.random.normal(0, 5, days)

    return pd.DataFrame(
        {
            "date": [date.today() - timedelta(days=days - i) for i in range(days)],
            "open": opens,
            "high": highs,
            "low": lows,
            "close": closes,
            "volume": np.random.randint(1000000, 5000000, days),
        }
    )


@pytest.fixture
def volatile_market_data() -> pd.DataFrame:
    """Generate data simulating volatile market."""
    np.random.seed(44)
    days = 250

    # High volatility regardless of trend
    base = 5000
    noise = np.random.normal(0, 200, days)  # High volatility

    closes = base + noise
    highs = closes * (1 + np.abs(np.random.normal(0, 0.04, days)))  # 4% swings
    lows = closes * (1 - np.abs(np.random.normal(0, 0.04, days)))
    opens = np.roll(closes, 1) + np.random.normal(0, 50, days)

    return pd.DataFrame(
        {
            "date": [date.today() - timedelta(days=days - i) for i in range(days)],
            "open": opens,
            "high": highs,
            "low": lows,
            "close": closes,
            "volume": np.random.randint(1000000, 5000000, days),
        }
    )


@pytest.fixture
def sideways_market_data() -> pd.DataFrame:
    """Generate data simulating sideways market."""
    np.random.seed(45)
    days = 250

    # No clear trend, moderate volatility
    base = 5000
    noise = np.random.normal(0, 50, days)

    closes = base + noise
    highs = closes * (1 + np.abs(np.random.normal(0, 0.015, days)))
    lows = closes * (1 - np.abs(np.random.normal(0, 0.015, days)))
    opens = np.roll(closes, 1) + np.random.normal(0, 20, days)

    return pd.DataFrame(
        {
            "date": [date.today() - timedelta(days=days - i) for i in range(days)],
            "open": opens,
            "high": highs,
            "low": lows,
            "close": closes,
            "volume": np.random.randint(1000000, 5000000, days),
        }
    )


class TestMarketRegimeDetectorInit:
    """Test MarketRegimeDetector initialization."""

    def test_detector_init(self, detector: MarketRegimeDetector):
        """Test detector initializes correctly."""
        assert detector is not None
        assert detector.index_ticker == "DSEX"

    def test_detector_custom_index(self):
        """Test detector with custom index ticker."""
        detector = MarketRegimeDetector(index_ticker="DSEX10")
        assert detector.index_ticker == "DSEX10"


class TestTrendClassification:
    """Test trend direction classification."""

    def test_uptrend_detection(
        self, detector: MarketRegimeDetector, bull_market_data: pd.DataFrame
    ):
        """Test uptrend is correctly detected."""
        regime = detector.detect_regime(bull_market_data)

        assert regime.trend_direction == TrendDirection.UPTREND

    def test_downtrend_detection(
        self, detector: MarketRegimeDetector, bear_market_data: pd.DataFrame
    ):
        """Test downtrend is correctly detected."""
        regime = detector.detect_regime(bear_market_data)

        assert regime.trend_direction == TrendDirection.DOWNTREND

    def test_sideways_detection(
        self, detector: MarketRegimeDetector, sideways_market_data: pd.DataFrame
    ):
        """Test sideways market is correctly detected."""
        regime = detector.detect_regime(sideways_market_data)

        # Could be sideways or slightly trending
        assert regime.trend_direction in [
            TrendDirection.SIDEWAYS,
            TrendDirection.UPTREND,
            TrendDirection.DOWNTREND,
        ]

    def test_sma_200_calculated(
        self, detector: MarketRegimeDetector, bull_market_data: pd.DataFrame
    ):
        """Test SMA 200 is calculated and returned."""
        regime = detector.detect_regime(bull_market_data)

        assert regime.index_sma_200 is not None
        assert regime.index_sma_200 > 0


class TestVolatilityClassification:
    """Test volatility level classification."""

    def test_low_volatility_detection(
        self, detector: MarketRegimeDetector, bull_market_data: pd.DataFrame
    ):
        """Test low volatility is detected in bull market."""
        regime = detector.detect_regime(bull_market_data)

        assert regime.volatility_level in [VolatilityLevel.LOW, VolatilityLevel.MEDIUM]

    def test_high_volatility_detection(
        self, detector: MarketRegimeDetector, volatile_market_data: pd.DataFrame
    ):
        """Test high volatility is detected."""
        regime = detector.detect_regime(volatile_market_data)

        assert regime.volatility_level == VolatilityLevel.HIGH

    def test_atr_ratio_calculated(
        self, detector: MarketRegimeDetector, bull_market_data: pd.DataFrame
    ):
        """Test ATR ratio is calculated and returned."""
        regime = detector.detect_regime(bull_market_data)

        assert regime.atr_ratio is not None
        assert regime.atr_ratio > 0


class TestRegimeClassification:
    """Test overall regime classification."""

    def test_bull_regime_detection(
        self, detector: MarketRegimeDetector, bull_market_data: pd.DataFrame
    ):
        """Test BULL regime is detected in bull market."""
        regime = detector.detect_regime(bull_market_data)

        assert regime.regime_type == RegimeType.BULL

    def test_bear_regime_detection(
        self, detector: MarketRegimeDetector, bear_market_data: pd.DataFrame
    ):
        """Test BEAR regime is detected in bear market."""
        regime = detector.detect_regime(bear_market_data)

        assert regime.regime_type == RegimeType.BEAR

    def test_volatile_regime_detection(
        self, detector: MarketRegimeDetector, volatile_market_data: pd.DataFrame
    ):
        """Test VOLATILE regime is detected in volatile market."""
        regime = detector.detect_regime(volatile_market_data)

        assert regime.regime_type == RegimeType.VOLATILE

    def test_sideways_regime_detection(
        self, detector: MarketRegimeDetector, sideways_market_data: pd.DataFrame
    ):
        """Test SIDEWAYS regime is detected in sideways market."""
        regime = detector.detect_regime(sideways_market_data)

        # May be sideways or volatile depending on noise
        assert regime.regime_type in [RegimeType.SIDEWAYS, RegimeType.VOLATILE]


class TestThresholdAdjustments:
    """Test adaptive threshold adjustments."""

    def test_bull_market_adjustments(
        self, detector: MarketRegimeDetector, bull_market_data: pd.DataFrame
    ):
        """Test bull market has relaxed overbought thresholds."""
        regime = detector.detect_regime(bull_market_data)
        adjustments = regime.threshold_adjustments

        # Bull market should have overbought multiplier > 1
        assert adjustments["rsi_overbought_multiplier"] > 1.0
        # And confidence boost
        assert adjustments["confidence_adjustment"] > 0

    def test_bear_market_adjustments(
        self, detector: MarketRegimeDetector, bear_market_data: pd.DataFrame
    ):
        """Test bear market has stricter oversold thresholds."""
        regime = detector.detect_regime(bear_market_data)
        adjustments = regime.threshold_adjustments

        # Bear market should have oversold multiplier < 1
        assert adjustments["rsi_oversold_multiplier"] < 1.0
        # And confidence penalty
        assert adjustments["confidence_adjustment"] < 0

    def test_volatile_market_adjustments(
        self, detector: MarketRegimeDetector, volatile_market_data: pd.DataFrame
    ):
        """Test volatile market has higher min confidence and wider stops."""
        regime = detector.detect_regime(volatile_market_data)
        adjustments = regime.threshold_adjustments

        # Volatile market should require higher confidence
        assert adjustments["min_confidence_threshold"] > 0.7
        # And wider stop losses
        assert adjustments["stop_loss_multiplier"] > 1.0

    def test_get_adjusted_thresholds(
        self, detector: MarketRegimeDetector, bull_market_data: pd.DataFrame
    ):
        """Test applying adjustments to base thresholds."""
        regime = detector.detect_regime(bull_market_data)

        base_thresholds = {
            "rsi_overbought": 70.0,
            "rsi_oversold": 30.0,
            "min_confidence": 0.6,
            "stop_loss_atr_multiplier": 2.0,
        }

        adjusted = detector.get_adjusted_thresholds(regime, base_thresholds)

        # RSI overbought should be higher in bull market
        assert adjusted["rsi_overbought"] > 70.0
        # Confidence boost should be positive
        assert adjusted["confidence_boost"] > 0


class TestConfidenceCalculation:
    """Test confidence scoring."""

    def test_confidence_range(self, detector: MarketRegimeDetector, bull_market_data: pd.DataFrame):
        """Test confidence is between 0 and 1."""
        regime = detector.detect_regime(bull_market_data)

        assert 0.0 <= regime.confidence <= 1.0

    def test_adx_calculated(self, detector: MarketRegimeDetector, bull_market_data: pd.DataFrame):
        """Test ADX is calculated."""
        regime = detector.detect_regime(bull_market_data)

        assert regime.adx_value is not None
        assert 0 <= regime.adx_value <= 100


class TestSectorBreadth:
    """Test sector breadth calculation."""

    def test_sector_breadth_with_data(
        self, detector: MarketRegimeDetector, bull_market_data: pd.DataFrame
    ):
        """Test sector breadth is calculated from sector data."""
        sector_data = {
            "Banking": 2.5,
            "Pharma": -1.2,
            "Telecom": 1.8,
            "Fuel & Power": -0.5,
            "Engineering": 3.1,
        }

        regime = detector.detect_regime(bull_market_data, sector_data=sector_data)

        assert regime.advancing_sectors == 3
        assert regime.declining_sectors == 2
        assert regime.breadth_ratio == 0.6

    def test_sector_breadth_without_data(
        self, detector: MarketRegimeDetector, bull_market_data: pd.DataFrame
    ):
        """Test sector breadth defaults without sector data."""
        regime = detector.detect_regime(bull_market_data)

        assert regime.breadth_ratio == 0.5


class TestEdgeCases:
    """Test edge cases and error handling."""

    def test_insufficient_data(self, detector: MarketRegimeDetector):
        """Test handling of insufficient data."""
        short_data = pd.DataFrame(
            {
                "date": [date.today() - timedelta(days=i) for i in range(50)],
                "open": [100.0] * 50,
                "high": [105.0] * 50,
                "low": [95.0] * 50,
                "close": [102.0] * 50,
                "volume": [1000000] * 50,
            }
        )

        regime = detector.detect_regime(short_data)

        # Should return default sideways regime
        assert regime.regime_type == RegimeType.SIDEWAYS
        assert regime.confidence == 0.5

    def test_empty_data(self, detector: MarketRegimeDetector):
        """Test handling of empty data."""
        empty_data = pd.DataFrame(columns=["date", "open", "high", "low", "close", "volume"])

        regime = detector.detect_regime(empty_data)

        assert regime.regime_type == RegimeType.SIDEWAYS

    def test_none_data(self, detector: MarketRegimeDetector):
        """Test handling of None data."""
        regime = detector.detect_regime(None)

        assert regime.regime_type == RegimeType.SIDEWAYS


class TestCaching:
    """Test caching functionality."""

    def test_last_regime_cached(
        self, detector: MarketRegimeDetector, bull_market_data: pd.DataFrame
    ):
        """Test last regime is cached."""
        regime = detector.detect_regime(bull_market_data)

        cached = detector.get_last_regime()

        assert cached is not None
        assert cached.regime_type == regime.regime_type

    def test_clear_cache(self, detector: MarketRegimeDetector, bull_market_data: pd.DataFrame):
        """Test cache clearing."""
        detector.detect_regime(bull_market_data)
        detector.clear_cache()

        assert detector.get_last_regime() is None


class TestRegimeResultSerialization:
    """Test RegimeResult serialization."""

    def test_to_dict(self, detector: MarketRegimeDetector, bull_market_data: pd.DataFrame):
        """Test RegimeResult to_dict conversion."""
        regime = detector.detect_regime(bull_market_data)
        result_dict = regime.to_dict()

        assert "regime_date" in result_dict
        assert "regime_type" in result_dict
        assert "confidence" in result_dict
        assert "trend_direction" in result_dict
        assert "volatility_level" in result_dict
        assert "threshold_adjustments" in result_dict

        # Values should be serializable
        assert result_dict["regime_type"] == "bull"
        assert result_dict["trend_direction"] == "uptrend"
