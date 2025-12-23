"""Tests for AdaptiveSignalEngine indicator calculation fallback.

Test Coverage:
- RSI calculation from prices
- MACD histogram calculation from prices
- SMA calculation from prices
- ADX calculation from prices
- ATR calculation from prices
- Edge cases (insufficient data, NaN values)
- Integration: _score_momentum with fallback
- Integration: _score_trend with fallback
"""

from datetime import date, timedelta
from unittest.mock import Mock

import numpy as np
import pandas as pd
import pytest

from src.fast_track.signal_engine import AdaptiveSignalEngine


@pytest.fixture
def signal_engine():
    """Create signal engine instance for testing."""
    return AdaptiveSignalEngine()


@pytest.fixture
def sample_price_df():
    """Create sample price DataFrame with realistic data (100 days)."""
    np.random.seed(42)
    n_days = 100

    # Generate trending price data
    base_price = 100
    trend = np.cumsum(np.random.randn(n_days) * 0.5)
    close = base_price + trend

    df = pd.DataFrame(
        {
            "date": [date.today() - timedelta(days=n_days - i - 1) for i in range(n_days)],
            "open": close - np.random.rand(n_days) * 2,
            "high": close + np.random.rand(n_days) * 3,
            "low": close - np.random.rand(n_days) * 3,
            "close": close,
            "volume": np.random.randint(100000, 1000000, n_days),
        }
    )
    return df


@pytest.fixture
def sample_profile():
    """Create mock stock profile."""
    profile = Mock()
    profile.rsi_overbought = 70.0
    profile.rsi_oversold = 30.0
    profile.volatility_category = "medium"
    profile.support_levels = [95.0, 90.0]
    profile.resistance_levels = [110.0, 115.0]
    return profile


@pytest.mark.unit
class TestRSICalculation:
    """Tests for RSI calculation from prices."""

    def test_calculate_rsi_basic(self, signal_engine, sample_price_df):
        """Test RSI calculation produces valid values."""
        rsi = signal_engine._calculate_rsi_from_prices(sample_price_df["close"])

        assert rsi is not None
        assert 0 <= rsi <= 100

    def test_calculate_rsi_insufficient_data(self, signal_engine):
        """Test RSI returns None with insufficient data."""
        short_prices = pd.Series([100, 101, 102, 103, 104])  # Only 5 points

        rsi = signal_engine._calculate_rsi_from_prices(short_prices, period=14)

        assert rsi is None

    def test_calculate_rsi_trending_up(self, signal_engine):
        """Test RSI shows overbought in strong uptrend."""
        # Create strongly trending up data (need enough points for RSI calculation)
        prices = pd.Series([100 + i * 2 for i in range(50)])

        rsi = signal_engine._calculate_rsi_from_prices(prices)

        assert rsi is not None
        assert rsi > 70  # Should be overbought

    def test_calculate_rsi_trending_down(self, signal_engine):
        """Test RSI shows oversold in strong downtrend."""
        # Create strongly trending down data
        prices = pd.Series([200 - i * 2 for i in range(30)])

        rsi = signal_engine._calculate_rsi_from_prices(prices)

        assert rsi is not None
        assert rsi < 30  # Should be oversold

    def test_calculate_rsi_exact_boundary(self, signal_engine):
        """Test RSI with exactly minimum required data points."""
        # Need period + 1 = 15 points minimum, but rolling needs at least period for valid output
        # With period=14, we need at least 16 data points for diff + rolling to produce valid RSI
        prices = pd.Series([100 + i * 0.5 for i in range(20)])

        rsi = signal_engine._calculate_rsi_from_prices(prices, period=14)

        assert rsi is not None
        assert 0 <= rsi <= 100


@pytest.mark.unit
class TestMACDCalculation:
    """Tests for MACD histogram calculation from prices."""

    def test_calculate_macd_basic(self, signal_engine, sample_price_df):
        """Test MACD calculation produces values."""
        macd_hist = signal_engine._calculate_macd_histogram_from_prices(sample_price_df["close"])

        assert macd_hist is not None
        assert isinstance(macd_hist, float)

    def test_calculate_macd_insufficient_data(self, signal_engine):
        """Test MACD returns None with insufficient data."""
        short_prices = pd.Series([100 + i for i in range(20)])  # Need 35+

        macd_hist = signal_engine._calculate_macd_histogram_from_prices(short_prices)

        assert macd_hist is None

    def test_calculate_macd_uptrend_positive(self, signal_engine):
        """Test MACD histogram is positive in uptrend."""
        # Create strongly trending up data
        prices = pd.Series([100 + i * 1.5 for i in range(50)])

        macd_hist = signal_engine._calculate_macd_histogram_from_prices(prices)

        assert macd_hist is not None
        assert macd_hist > 0  # Should be positive in uptrend

    def test_calculate_macd_downtrend_negative(self, signal_engine):
        """Test MACD histogram is negative in downtrend."""
        # Create strongly trending down data
        prices = pd.Series([200 - i * 1.5 for i in range(50)])

        macd_hist = signal_engine._calculate_macd_histogram_from_prices(prices)

        assert macd_hist is not None
        assert macd_hist < 0  # Should be negative in downtrend


@pytest.mark.unit
class TestSMACalculation:
    """Tests for SMA calculation from prices."""

    def test_calculate_sma_20(self, signal_engine, sample_price_df):
        """Test SMA 20 calculation."""
        sma = signal_engine._calculate_sma_from_prices(sample_price_df["close"], 20)

        assert sma is not None
        # SMA should be close to recent prices
        recent_avg = sample_price_df["close"].tail(20).mean()
        assert abs(sma - recent_avg) < 0.01  # Should match

    def test_calculate_sma_50(self, signal_engine, sample_price_df):
        """Test SMA 50 calculation."""
        sma = signal_engine._calculate_sma_from_prices(sample_price_df["close"], 50)

        assert sma is not None
        recent_avg = sample_price_df["close"].tail(50).mean()
        assert abs(sma - recent_avg) < 0.01

    def test_calculate_sma_insufficient_data(self, signal_engine):
        """Test SMA returns None with insufficient data."""
        short_prices = pd.Series([100, 101, 102, 103, 104])

        sma = signal_engine._calculate_sma_from_prices(short_prices, 20)

        assert sma is None

    def test_calculate_sma_exact_boundary(self, signal_engine):
        """Test SMA with exactly required data points."""
        prices = pd.Series([100 + i for i in range(20)])

        sma = signal_engine._calculate_sma_from_prices(prices, 20)

        assert sma is not None
        assert abs(sma - prices.mean()) < 0.01


@pytest.mark.unit
class TestADXCalculation:
    """Tests for ADX calculation from prices."""

    def test_calculate_adx_basic(self, signal_engine, sample_price_df):
        """Test ADX calculation produces values."""
        adx = signal_engine._calculate_adx_from_prices(sample_price_df)

        assert adx is not None
        assert 0 <= adx <= 100

    def test_calculate_adx_insufficient_data(self, signal_engine):
        """Test ADX returns None with insufficient data."""
        short_df = pd.DataFrame(
            {
                "high": [105, 106, 107],
                "low": [95, 96, 97],
                "close": [100, 101, 102],
            }
        )

        adx = signal_engine._calculate_adx_from_prices(short_df)

        assert adx is None

    def test_calculate_adx_strong_trend(self, signal_engine):
        """Test ADX shows high value in strong trend."""
        n_days = 50
        # Create strong uptrend
        df = pd.DataFrame(
            {
                "high": [100 + i * 2 + 2 for i in range(n_days)],
                "low": [100 + i * 2 - 1 for i in range(n_days)],
                "close": [100 + i * 2 for i in range(n_days)],
            }
        )

        adx = signal_engine._calculate_adx_from_prices(df)

        assert adx is not None
        assert adx > 25  # Should show trending market


@pytest.mark.unit
class TestATRCalculation:
    """Tests for ATR calculation from prices."""

    def test_calculate_atr_basic(self, signal_engine, sample_price_df):
        """Test ATR calculation produces values."""
        atr = signal_engine._calculate_atr_from_prices(sample_price_df)

        assert atr is not None
        assert atr > 0

    def test_calculate_atr_insufficient_data(self, signal_engine):
        """Test ATR returns None with insufficient data."""
        short_df = pd.DataFrame(
            {
                "high": [105, 106, 107],
                "low": [95, 96, 97],
                "close": [100, 101, 102],
            }
        )

        atr = signal_engine._calculate_atr_from_prices(short_df)

        assert atr is None

    def test_calculate_atr_volatile_market(self, signal_engine):
        """Test ATR is higher in volatile market."""
        n_days = 30
        # Create volatile data
        volatile_df = pd.DataFrame(
            {
                "high": [100 + (i % 2) * 10 for i in range(n_days)],
                "low": [90 - (i % 2) * 5 for i in range(n_days)],
                "close": [95 + (i % 2) * 5 for i in range(n_days)],
            }
        )

        # Create stable data
        stable_df = pd.DataFrame(
            {
                "high": [101 for _ in range(n_days)],
                "low": [99 for _ in range(n_days)],
                "close": [100 for _ in range(n_days)],
            }
        )

        volatile_atr = signal_engine._calculate_atr_from_prices(volatile_df)
        stable_atr = signal_engine._calculate_atr_from_prices(stable_df)

        assert volatile_atr is not None
        assert stable_atr is not None
        assert volatile_atr > stable_atr


@pytest.mark.unit
class TestScoreMomentumFallback:
    """Tests for _score_momentum with indicator fallback."""

    def test_score_momentum_with_db_indicators(
        self, signal_engine, sample_price_df, sample_profile
    ):
        """Test momentum scoring uses database indicators when available."""
        indicators = {"rsi": 25.0, "macd_histogram": 0.5}  # Oversold, bullish

        score = signal_engine._score_momentum(indicators, sample_profile, sample_price_df)

        assert score > 0  # Should be bullish

    def test_score_momentum_fallback_calculation(
        self, signal_engine, sample_price_df, sample_profile
    ):
        """Test momentum scoring calculates from prices when DB empty."""
        indicators = {}  # Empty - force calculation

        score = signal_engine._score_momentum(indicators, sample_profile, sample_price_df)

        # Should produce a valid score, not neutral
        assert -1.0 <= score <= 1.0

    def test_score_momentum_partial_fallback(self, signal_engine, sample_price_df, sample_profile):
        """Test with RSI in DB but MACD missing."""
        indicators = {"rsi": 35.0}  # Only RSI, no MACD

        score = signal_engine._score_momentum(indicators, sample_profile, sample_price_df)

        assert -1.0 <= score <= 1.0

    def test_score_momentum_overbought_negative(
        self, signal_engine, sample_price_df, sample_profile
    ):
        """Test overbought RSI produces negative score."""
        indicators = {"rsi": 85.0, "macd_histogram": -0.5}

        score = signal_engine._score_momentum(indicators, sample_profile, sample_price_df)

        assert score < 0  # Should be bearish

    def test_score_momentum_oversold_positive(self, signal_engine, sample_price_df, sample_profile):
        """Test oversold RSI produces positive score."""
        indicators = {"rsi": 20.0, "macd_histogram": 0.5}

        score = signal_engine._score_momentum(indicators, sample_profile, sample_price_df)

        assert score > 0  # Should be bullish


@pytest.mark.unit
class TestScoreTrendFallback:
    """Tests for _score_trend with indicator fallback."""

    def test_score_trend_with_db_indicators(self, signal_engine, sample_price_df, sample_profile):
        """Test trend scoring uses database indicators when available."""
        price = float(sample_price_df.iloc[-1]["close"])
        indicators = {
            "sma_20": price - 5,  # Price above SMA 20
            "sma_50": price - 10,  # SMA 20 above SMA 50
            "adx": 35.0,  # Strong trend
        }

        score = signal_engine._score_trend(indicators, sample_profile, sample_price_df)

        # Should be bullish (price > sma20 > sma50, strong trend)
        assert score > 0.5

    def test_score_trend_fallback_calculation(self, signal_engine, sample_price_df, sample_profile):
        """Test trend scoring calculates from prices when DB empty."""
        indicators = {}  # Empty - force calculation

        score = signal_engine._score_trend(indicators, sample_profile, sample_price_df)

        # Should produce a valid score
        assert -1.0 <= score <= 1.0

    def test_score_trend_downtrend_negative(self, signal_engine, sample_price_df, sample_profile):
        """Test downtrend produces negative score."""
        price = float(sample_price_df.iloc[-1]["close"])
        indicators = {
            "sma_20": price + 5,  # Price below SMA 20
            "sma_50": price + 10,  # SMA 20 below SMA 50
            "adx": 35.0,  # Strong trend
        }

        score = signal_engine._score_trend(indicators, sample_profile, sample_price_df)

        assert score < 0  # Should be bearish


@pytest.mark.unit
class TestEdgeCases:
    """Tests for edge cases and error handling."""

    def test_rsi_constant_prices(self, signal_engine):
        """Test RSI calculation with constant prices."""
        constant_prices = pd.Series([100.0] * 50)

        # Should handle division by zero gracefully
        rsi = signal_engine._calculate_rsi_from_prices(constant_prices)

        # Should return None or a valid value, not raise exception
        assert rsi is None or (0 <= rsi <= 100)

    def test_score_momentum_with_nan_rsi(self, signal_engine, sample_price_df, sample_profile):
        """Test scoring handles NaN indicator values."""
        indicators = {"rsi": float("nan"), "macd_histogram": float("nan")}

        # Should fallback to calculation, not crash
        score = signal_engine._score_momentum(indicators, sample_profile, sample_price_df)
        assert -1.0 <= score <= 1.0

    def test_score_trend_with_nan_values(self, signal_engine, sample_price_df, sample_profile):
        """Test trend scoring handles NaN indicator values."""
        indicators = {"sma_20": float("nan"), "sma_50": float("nan"), "adx": float("nan")}

        # Should fallback to calculation, not crash
        score = signal_engine._score_trend(indicators, sample_profile, sample_price_df)
        assert -1.0 <= score <= 1.0

    def test_empty_dataframe_handling(self, signal_engine, sample_profile):
        """Test handling of empty DataFrame."""
        empty_df = pd.DataFrame(
            {"date": [], "open": [], "high": [], "low": [], "close": [], "volume": []}
        )

        # RSI should return None
        rsi = signal_engine._calculate_rsi_from_prices(empty_df.get("close", pd.Series()))
        assert rsi is None

    def test_single_row_dataframe(self, signal_engine, sample_profile):
        """Test handling of single row DataFrame."""
        single_df = pd.DataFrame(
            {
                "date": [date.today()],
                "open": [100.0],
                "high": [105.0],
                "low": [95.0],
                "close": [102.0],
                "volume": [1000000],
            }
        )

        # All calculations should return None for single row
        rsi = signal_engine._calculate_rsi_from_prices(single_df["close"])
        sma = signal_engine._calculate_sma_from_prices(single_df["close"], 20)
        atr = signal_engine._calculate_atr_from_prices(single_df)

        assert rsi is None
        assert sma is None
        assert atr is None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
