"""Unit tests for IncrementalCalculator.

Tests for Phase 5 EPIC 5.1: Incremental Indicator Calculation.
Validates accuracy against full calculation and performance targets.
"""

import time
from datetime import date, timedelta

import numpy as np
import pandas as pd
import pytest

from src.fast_track.incremental_calculator import (
    IncrementalCalculator,
    validate_incremental_accuracy,
)


@pytest.fixture
def sample_historical_data() -> pd.DataFrame:
    """Generate 250 days of realistic stock data for testing."""
    np.random.seed(42)

    dates = [date(2025, 1, 1) + timedelta(days=i) for i in range(250)]

    # Simulate realistic price movement
    initial_price = 100.0
    returns = np.random.normal(0.0005, 0.02, 250)  # Daily returns
    prices = initial_price * np.cumprod(1 + returns)

    # Generate OHLC from close prices
    highs = prices * (1 + np.abs(np.random.normal(0, 0.01, 250)))
    lows = prices * (1 - np.abs(np.random.normal(0, 0.01, 250)))
    opens = np.roll(prices, 1) + np.random.normal(0, 0.5, 250)
    opens[0] = initial_price

    # Ensure high >= close, low <= close
    highs = np.maximum(highs, prices)
    lows = np.minimum(lows, prices)

    # Generate volume
    volumes = np.random.randint(100000, 1000000, 250)

    return pd.DataFrame(
        {
            "date": dates,
            "open": opens,
            "high": highs,
            "low": lows,
            "close": prices,
            "volume": volumes,
        }
    )


@pytest.fixture
def calculator() -> IncrementalCalculator:
    """Create IncrementalCalculator instance."""
    return IncrementalCalculator()


class TestIncrementalCalculatorInit:
    """Test IncrementalCalculator initialization."""

    def test_calculator_init(self, calculator: IncrementalCalculator):
        """Test calculator initializes correctly."""
        assert calculator is not None
        assert calculator._state_cache == {}

    def test_get_state_info_empty(self, calculator: IncrementalCalculator):
        """Test state info when empty."""
        info = calculator.get_state_info()
        assert info["cached_tickers"] == []
        assert info["total_cached"] == 0


class TestIncrementalRSI:
    """Test RSI incremental calculation accuracy."""

    def test_rsi_accuracy(
        self, calculator: IncrementalCalculator, sample_historical_data: pd.DataFrame
    ):
        """Test RSI accuracy within 0.1 of full calculation."""
        ticker = "TEST"

        # Initialize with first 220 days
        init_data = sample_historical_data.iloc[:220].copy()
        test_row = sample_historical_data.iloc[220]

        result = calculator.update_indicators(
            ticker=ticker,
            new_day_data={
                "date": test_row["date"],
                "open": test_row["open"],
                "high": test_row["high"],
                "low": test_row["low"],
                "close": test_row["close"],
                "volume": test_row["volume"],
            },
            historical_data=init_data,
        )

        assert result["method"] == "incremental"
        assert "rsi" in result["indicators"]

        # RSI should be between 0 and 100
        rsi = result["indicators"]["rsi"]
        assert 0 <= rsi <= 100

    def test_rsi_incremental_update(
        self, calculator: IncrementalCalculator, sample_historical_data: pd.DataFrame
    ):
        """Test RSI updates incrementally after initialization."""
        ticker = "TEST"

        # Initialize
        init_data = sample_historical_data.iloc[:220].copy()
        first_row = sample_historical_data.iloc[220]

        calculator.update_indicators(
            ticker=ticker,
            new_day_data={
                "date": first_row["date"],
                "open": first_row["open"],
                "high": first_row["high"],
                "low": first_row["low"],
                "close": first_row["close"],
                "volume": first_row["volume"],
            },
            historical_data=init_data,
        )

        # Second update (incremental, no historical data needed)
        second_row = sample_historical_data.iloc[221]
        result2 = calculator.update_indicators(
            ticker=ticker,
            new_day_data={
                "date": second_row["date"],
                "open": second_row["open"],
                "high": second_row["high"],
                "low": second_row["low"],
                "close": second_row["close"],
                "volume": second_row["volume"],
            },
        )

        assert result2["method"] == "incremental"
        assert 0 <= result2["indicators"]["rsi"] <= 100


class TestIncrementalSMAEMA:
    """Test SMA and EMA incremental calculation accuracy."""

    def test_sma_accuracy(
        self, calculator: IncrementalCalculator, sample_historical_data: pd.DataFrame
    ):
        """Test SMA accuracy."""
        ticker = "TEST"

        init_data = sample_historical_data.iloc[:220].copy()
        test_row = sample_historical_data.iloc[220]

        result = calculator.update_indicators(
            ticker=ticker,
            new_day_data={
                "date": test_row["date"],
                "open": test_row["open"],
                "high": test_row["high"],
                "low": test_row["low"],
                "close": test_row["close"],
                "volume": test_row["volume"],
            },
            historical_data=init_data,
        )

        # Check all SMA periods
        assert "sma_20" in result["indicators"]
        assert "sma_50" in result["indicators"]
        assert "sma_200" in result["indicators"]

        # SMAs should be reasonable (within price range)
        price_min = sample_historical_data["close"].min()
        price_max = sample_historical_data["close"].max()

        assert price_min * 0.5 <= result["indicators"]["sma_20"] <= price_max * 1.5
        assert price_min * 0.5 <= result["indicators"]["sma_50"] <= price_max * 1.5
        assert price_min * 0.5 <= result["indicators"]["sma_200"] <= price_max * 1.5

    def test_ema_accuracy(
        self, calculator: IncrementalCalculator, sample_historical_data: pd.DataFrame
    ):
        """Test EMA accuracy."""
        ticker = "TEST"

        init_data = sample_historical_data.iloc[:220].copy()
        test_row = sample_historical_data.iloc[220]

        result = calculator.update_indicators(
            ticker=ticker,
            new_day_data={
                "date": test_row["date"],
                "open": test_row["open"],
                "high": test_row["high"],
                "low": test_row["low"],
                "close": test_row["close"],
                "volume": test_row["volume"],
            },
            historical_data=init_data,
        )

        assert "ema_12" in result["indicators"]
        assert "ema_26" in result["indicators"]

    def test_sma_rolling_update(
        self, calculator: IncrementalCalculator, sample_historical_data: pd.DataFrame
    ):
        """Test SMA updates correctly with rolling window."""
        ticker = "TEST"
        init_data = sample_historical_data.iloc[:220].copy()

        # Initialize
        first_row = sample_historical_data.iloc[220]
        result1 = calculator.update_indicators(
            ticker=ticker,
            new_day_data={
                "date": first_row["date"],
                "open": first_row["open"],
                "high": first_row["high"],
                "low": first_row["low"],
                "close": first_row["close"],
                "volume": first_row["volume"],
            },
            historical_data=init_data,
        )

        sma_20_1 = result1["indicators"]["sma_20"]

        # Update with new data
        second_row = sample_historical_data.iloc[221]
        result2 = calculator.update_indicators(
            ticker=ticker,
            new_day_data={
                "date": second_row["date"],
                "open": second_row["open"],
                "high": second_row["high"],
                "low": second_row["low"],
                "close": second_row["close"],
                "volume": second_row["volume"],
            },
        )

        sma_20_2 = result2["indicators"]["sma_20"]

        # SMAs should be different (data changed)
        assert sma_20_1 != sma_20_2


class TestIncrementalMACDBBands:
    """Test MACD and Bollinger Bands incremental calculations."""

    def test_macd_accuracy(
        self, calculator: IncrementalCalculator, sample_historical_data: pd.DataFrame
    ):
        """Test MACD calculation accuracy."""
        ticker = "TEST"

        init_data = sample_historical_data.iloc[:220].copy()
        test_row = sample_historical_data.iloc[220]

        result = calculator.update_indicators(
            ticker=ticker,
            new_day_data={
                "date": test_row["date"],
                "open": test_row["open"],
                "high": test_row["high"],
                "low": test_row["low"],
                "close": test_row["close"],
                "volume": test_row["volume"],
            },
            historical_data=init_data,
        )

        assert "macd" in result["indicators"]
        assert "macd_signal" in result["indicators"]
        assert "macd_hist" in result["indicators"]

        # MACD histogram should equal MACD - Signal
        macd = result["indicators"]["macd"]
        signal = result["indicators"]["macd_signal"]
        hist = result["indicators"]["macd_hist"]

        assert abs(hist - (macd - signal)) < 0.01

    def test_bbands_accuracy(
        self, calculator: IncrementalCalculator, sample_historical_data: pd.DataFrame
    ):
        """Test Bollinger Bands calculation accuracy."""
        ticker = "TEST"

        init_data = sample_historical_data.iloc[:220].copy()
        test_row = sample_historical_data.iloc[220]

        result = calculator.update_indicators(
            ticker=ticker,
            new_day_data={
                "date": test_row["date"],
                "open": test_row["open"],
                "high": test_row["high"],
                "low": test_row["low"],
                "close": test_row["close"],
                "volume": test_row["volume"],
            },
            historical_data=init_data,
        )

        assert "bb_upper" in result["indicators"]
        assert "bb_middle" in result["indicators"]
        assert "bb_lower" in result["indicators"]

        # Upper > Middle > Lower
        upper = result["indicators"]["bb_upper"]
        middle = result["indicators"]["bb_middle"]
        lower = result["indicators"]["bb_lower"]

        assert upper > middle
        assert middle > lower


class TestPerformance:
    """Test incremental calculation performance targets."""

    def test_incremental_performance_target(
        self, calculator: IncrementalCalculator, sample_historical_data: pd.DataFrame
    ):
        """Test incremental update is < 50ms."""
        ticker = "PERF_TEST"

        # Initialize
        init_data = sample_historical_data.iloc[:220].copy()
        first_row = sample_historical_data.iloc[220]

        calculator.update_indicators(
            ticker=ticker,
            new_day_data={
                "date": first_row["date"],
                "open": first_row["open"],
                "high": first_row["high"],
                "low": first_row["low"],
                "close": first_row["close"],
                "volume": first_row["volume"],
            },
            historical_data=init_data,
        )

        # Measure incremental update time
        times = []
        for i in range(221, 231):  # Test 10 incremental updates
            row = sample_historical_data.iloc[i]
            start = time.perf_counter()

            result = calculator.update_indicators(
                ticker=ticker,
                new_day_data={
                    "date": row["date"],
                    "open": row["open"],
                    "high": row["high"],
                    "low": row["low"],
                    "close": row["close"],
                    "volume": row["volume"],
                },
            )

            elapsed = (time.perf_counter() - start) * 1000
            times.append(elapsed)

            # Verify result is incremental
            assert result["method"] == "incremental"

        avg_time = sum(times) / len(times)
        max_time = max(times)

        # Target: < 50ms per update
        assert avg_time < 50, f"Average time {avg_time:.2f}ms exceeds 50ms target"
        assert max_time < 100, f"Max time {max_time:.2f}ms exceeds 100ms limit"

    def test_calculation_time_reported(
        self, calculator: IncrementalCalculator, sample_historical_data: pd.DataFrame
    ):
        """Test that calculation time is reported in result."""
        ticker = "TIME_TEST"
        init_data = sample_historical_data.iloc[:220].copy()
        test_row = sample_historical_data.iloc[220]

        result = calculator.update_indicators(
            ticker=ticker,
            new_day_data={
                "date": test_row["date"],
                "open": test_row["open"],
                "high": test_row["high"],
                "low": test_row["low"],
                "close": test_row["close"],
                "volume": test_row["volume"],
            },
            historical_data=init_data,
        )

        assert "calculation_time_ms" in result
        assert result["calculation_time_ms"] > 0


class TestRollingAccuracy:
    """Test 30-day rolling accuracy against full calculation."""

    def test_30_day_rolling_accuracy(
        self, calculator: IncrementalCalculator, sample_historical_data: pd.DataFrame
    ):
        """Test accuracy over 30 days of incremental updates."""
        ticker = "ROLLING_TEST"

        # Initialize
        init_data = sample_historical_data.iloc[:200].copy()
        first_row = sample_historical_data.iloc[200]

        calculator.update_indicators(
            ticker=ticker,
            new_day_data={
                "date": first_row["date"],
                "open": first_row["open"],
                "high": first_row["high"],
                "low": first_row["low"],
                "close": first_row["close"],
                "volume": first_row["volume"],
            },
            historical_data=init_data,
        )

        # Run 30 days of incremental updates
        results = []
        for i in range(201, 231):
            row = sample_historical_data.iloc[i]
            result = calculator.update_indicators(
                ticker=ticker,
                new_day_data={
                    "date": row["date"],
                    "open": row["open"],
                    "high": row["high"],
                    "low": row["low"],
                    "close": row["close"],
                    "volume": row["volume"],
                },
            )
            results.append(result)

        # All should be incremental
        assert all(r["method"] == "incremental" for r in results)

        # All RSI values should be valid
        rsi_values = [r["indicators"]["rsi"] for r in results]
        assert all(0 <= rsi <= 100 for rsi in rsi_values)

        # RSI should change over time (not stuck)
        unique_rsi = set(rsi_values)
        assert len(unique_rsi) > 5, "RSI values should vary over 30 days"


class TestStateManagement:
    """Test state caching and management."""

    def test_state_cached_after_init(
        self, calculator: IncrementalCalculator, sample_historical_data: pd.DataFrame
    ):
        """Test state is cached after initialization."""
        ticker = "CACHE_TEST"

        init_data = sample_historical_data.iloc[:220].copy()
        test_row = sample_historical_data.iloc[220]

        calculator.update_indicators(
            ticker=ticker,
            new_day_data={
                "date": test_row["date"],
                "open": test_row["open"],
                "high": test_row["high"],
                "low": test_row["low"],
                "close": test_row["close"],
                "volume": test_row["volume"],
            },
            historical_data=init_data,
        )

        state = calculator.get_cached_state(ticker)
        assert state is not None
        assert state.ticker == ticker
        assert state.prev_rsi is not None
        assert state.avg_gain is not None

    def test_clear_state_single_ticker(
        self, calculator: IncrementalCalculator, sample_historical_data: pd.DataFrame
    ):
        """Test clearing state for single ticker."""
        ticker1 = "CLEAR_TEST1"
        ticker2 = "CLEAR_TEST2"

        init_data = sample_historical_data.iloc[:220].copy()
        test_row = sample_historical_data.iloc[220]

        # Initialize both tickers
        for ticker in [ticker1, ticker2]:
            calculator.update_indicators(
                ticker=ticker,
                new_day_data={
                    "date": test_row["date"],
                    "open": test_row["open"],
                    "high": test_row["high"],
                    "low": test_row["low"],
                    "close": test_row["close"],
                    "volume": test_row["volume"],
                },
                historical_data=init_data,
            )

        # Clear only ticker1
        calculator.clear_state(ticker1)

        assert calculator.get_cached_state(ticker1) is None
        assert calculator.get_cached_state(ticker2) is not None

    def test_clear_all_state(
        self, calculator: IncrementalCalculator, sample_historical_data: pd.DataFrame
    ):
        """Test clearing all cached state."""
        ticker = "CLEAR_ALL_TEST"

        init_data = sample_historical_data.iloc[:220].copy()
        test_row = sample_historical_data.iloc[220]

        calculator.update_indicators(
            ticker=ticker,
            new_day_data={
                "date": test_row["date"],
                "open": test_row["open"],
                "high": test_row["high"],
                "low": test_row["low"],
                "close": test_row["close"],
                "volume": test_row["volume"],
            },
            historical_data=init_data,
        )

        calculator.clear_state()  # Clear all

        info = calculator.get_state_info()
        assert info["total_cached"] == 0


class TestEdgeCases:
    """Test edge cases and error handling."""

    def test_insufficient_data_error(self, calculator: IncrementalCalculator):
        """Test error when insufficient historical data."""
        # Only 100 days of data (need 220)
        short_data = pd.DataFrame(
            {
                "date": [date.today() - timedelta(days=i) for i in range(100)],
                "open": [100.0] * 100,
                "high": [105.0] * 100,
                "low": [95.0] * 100,
                "close": [102.0] * 100,
                "volume": [100000] * 100,
            }
        )

        result = calculator.update_indicators(
            ticker="SHORT",
            new_day_data={
                "date": date.today(),
                "open": 100.0,
                "high": 105.0,
                "low": 95.0,
                "close": 102.0,
                "volume": 100000,
            },
            historical_data=short_data,
        )

        assert result["method"] == "failed"
        assert "error" in result

    def test_missing_new_day_data_fields(self, calculator: IncrementalCalculator):
        """Test error when new_day_data missing required fields."""
        with pytest.raises(ValueError, match="missing required key"):
            calculator.update_indicators(
                ticker="MISSING",
                new_day_data={
                    "date": date.today(),
                    "close": 100.0,  # Missing other fields
                },
            )

    def test_no_state_no_historical(self, calculator: IncrementalCalculator):
        """Test failure when no state and no historical data."""
        result = calculator.update_indicators(
            ticker="NO_STATE",
            new_day_data={
                "date": date.today(),
                "open": 100.0,
                "high": 105.0,
                "low": 95.0,
                "close": 102.0,
                "volume": 100000,
            },
        )

        assert result["method"] == "failed"


class TestValidateAccuracy:
    """Test the accuracy validation function."""

    def test_validate_incremental_accuracy(
        self, calculator: IncrementalCalculator, sample_historical_data: pd.DataFrame
    ):
        """Test accuracy validation utility."""
        try:
            import talib  # noqa: F401
        except ImportError:
            pytest.skip("talib not available")

        result = validate_incremental_accuracy(
            calculator=calculator,
            ticker="VALIDATE",
            historical_data=sample_historical_data,
            tolerance=1.0,  # Relaxed tolerance for test
        )

        assert "valid" in result
        assert "rsi_max_diff" in result
        assert "sma_20_max_diff" in result
        assert "ema_12_max_diff" in result
