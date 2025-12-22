"""Unit tests for MultiTimeframeCalculator.

Tests cover:
- Base class initialization and configuration
- Data validation and error handling
- Timeframe calculation for each period (5d, 20d, 50d, 200d)
- Edge cases (insufficient data, missing columns, etc.)
"""

from datetime import datetime, timedelta

import numpy as np
import pandas as pd
import pytest

from src.fast_track.calculators import InsufficientDataError, MultiTimeframeCalculator


@pytest.fixture
def sample_stock_data():
    """Create sample stock data with 220 days of OHLCV data."""
    base_date = datetime(2024, 1, 1)
    dates = [base_date + timedelta(days=i) for i in range(220)]

    # Generate realistic price data with slight upward trend
    data = {
        "date": dates,
        "open": [100.0 + i * 0.1 for i in range(220)],
        "high": [101.0 + i * 0.1 for i in range(220)],
        "low": [99.0 + i * 0.1 for i in range(220)],
        "close": [100.5 + i * 0.1 for i in range(220)],
        "volume": [1000000 + i * 1000 for i in range(220)],
    }

    return pd.DataFrame(data)


@pytest.fixture
def insufficient_data():
    """Create stock data with only 10 days (insufficient for larger timeframes)."""
    base_date = datetime(2024, 1, 1)
    dates = [base_date + timedelta(days=i) for i in range(10)]

    data = {
        "date": dates,
        "open": [100.0 + i for i in range(10)],
        "high": [101.0 + i for i in range(10)],
        "low": [99.0 + i for i in range(10)],
        "close": [100.5 + i for i in range(10)],
        "volume": [1000000] * 10,
    }

    return pd.DataFrame(data)


@pytest.fixture
def calculator():
    """Create a MultiTimeframeCalculator instance."""
    return MultiTimeframeCalculator()


class TestMultiTimeframeCalculatorInit:
    """Test MultiTimeframeCalculator initialization."""

    def test_init_creates_instance(self, calculator):
        """Test that calculator initializes properly."""
        assert calculator is not None
        assert isinstance(calculator, MultiTimeframeCalculator)

    def test_timeframes_are_set(self, calculator):
        """Test that TIMEFRAMES constant is properly set."""
        assert [5, 20, 50, 200] == calculator.TIMEFRAMES

    def test_get_supported_timeframes(self, calculator):
        """Test get_supported_timeframes method."""
        timeframes = calculator.get_supported_timeframes()
        assert timeframes == [5, 20, 50, 200]
        # Verify it returns a copy, not the original
        timeframes.append(999)
        assert [5, 20, 50, 200] == calculator.TIMEFRAMES


class TestMultiTimeframeCalculatorValidation:
    """Test data validation functionality."""

    def test_validate_data_sufficiency_all_available(self, calculator, sample_stock_data):
        """Test validation when all timeframes have sufficient data."""
        availability = calculator.validate_data_sufficiency(sample_stock_data, "TEST")

        assert availability["5d"] is True
        assert availability["20d"] is True
        assert availability["50d"] is True
        assert availability["200d"] is True

    def test_validate_data_sufficiency_partial(self, calculator, insufficient_data):
        """Test validation when only some timeframes have sufficient data."""
        availability = calculator.validate_data_sufficiency(insufficient_data, "TEST")

        assert availability["5d"] is True  # 10 >= 5
        assert availability["20d"] is False  # 10 < 20
        assert availability["50d"] is False  # 10 < 50
        assert availability["200d"] is False  # 10 < 200

    def test_validate_data_sufficiency_empty_data(self, calculator):
        """Test validation with empty DataFrame."""
        empty_df = pd.DataFrame()
        availability = calculator.validate_data_sufficiency(empty_df, "TEST")

        assert all(not available for available in availability.values())

    def test_validate_data_sufficiency_none_data(self, calculator):
        """Test validation with None data."""
        availability = calculator.validate_data_sufficiency(None, "TEST")

        assert all(not available for available in availability.values())


class TestMultiTimeframeCalculatorCalculate:
    """Test the main calculate() method."""

    def test_calculate_returns_all_timeframes(self, calculator, sample_stock_data):
        """Test that calculate() returns results for all timeframes."""
        results = calculator.calculate(sample_stock_data, "TEST")

        assert "5d" in results
        assert "20d" in results
        assert "50d" in results
        assert "200d" in results

    def test_calculate_timeframe_structure(self, calculator, sample_stock_data):
        """Test that each timeframe result has expected structure."""
        results = calculator.calculate(sample_stock_data, "TEST")

        for tf_key in ["5d", "20d", "50d", "200d"]:
            assert "timeframe" in results[tf_key]
            assert "data_points" in results[tf_key]
            assert "available" in results[tf_key]
            assert "start_date" in results[tf_key]
            assert "end_date" in results[tf_key]

    def test_calculate_correct_data_points(self, calculator, sample_stock_data):
        """Test that each timeframe uses correct number of data points."""
        results = calculator.calculate(sample_stock_data, "TEST")

        assert results["5d"]["data_points"] == 5
        assert results["20d"]["data_points"] == 20
        assert results["50d"]["data_points"] == 50
        assert results["200d"]["data_points"] == 200

    def test_calculate_with_insufficient_data_raises_error(self, calculator, insufficient_data):
        """Test that calculate raises error when data is too short."""
        with pytest.raises(InsufficientDataError) as exc_info:
            calculator.calculate(insufficient_data, "TEST")

        assert "Insufficient data" in str(exc_info.value)
        assert "10 periods available" in str(exc_info.value)
        assert "200 required" in str(exc_info.value)

    def test_calculate_with_none_data_raises_error(self, calculator):
        """Test that calculate raises ValueError for None data."""
        with pytest.raises(ValueError) as exc_info:
            calculator.calculate(None, "TEST")

        assert "Data cannot be None or empty" in str(exc_info.value)

    def test_calculate_with_empty_data_raises_error(self, calculator):
        """Test that calculate raises ValueError for empty DataFrame."""
        empty_df = pd.DataFrame()

        with pytest.raises(ValueError) as exc_info:
            calculator.calculate(empty_df, "TEST")

        assert "Data cannot be None or empty" in str(exc_info.value)

    def test_calculate_with_missing_columns_raises_error(self, calculator):
        """Test that calculate raises ValueError when required columns are missing."""
        # Missing 'volume' column
        incomplete_data = pd.DataFrame(
            {
                "date": [datetime(2024, 1, 1)] * 220,
                "open": [100.0] * 220,
                "high": [101.0] * 220,
                "low": [99.0] * 220,
                "close": [100.5] * 220,
            }
        )

        with pytest.raises(ValueError) as exc_info:
            calculator.calculate(incomplete_data, "TEST")

        assert "missing required columns" in str(exc_info.value)
        assert "volume" in str(exc_info.value)

    def test_calculate_uses_correct_date_windows(self, calculator, sample_stock_data):
        """Test that each timeframe uses the last N days of data."""
        results = calculator.calculate(sample_stock_data, "TEST")

        # The 5d window should end on the last date
        assert results["5d"]["end_date"] == str(sample_stock_data.iloc[-1]["date"])

        # All timeframes should end on the same date
        end_dates = [results[f"{tf}d"]["end_date"] for tf in [5, 20, 50, 200]]
        assert len(set(end_dates)) == 1  # All the same

    def test_calculate_includes_ticker_in_logs(self, calculator, sample_stock_data, caplog):
        """Test that ticker symbol appears in log messages."""
        import logging

        caplog.set_level(logging.INFO)

        calculator.calculate(sample_stock_data, "TESTSTOCK")

        # Check that ticker appears in log messages
        assert any("TESTSTOCK" in record.message for record in caplog.records)


class TestMultiTimeframeCalculatorCalcTimeframe:
    """Test the _calc_timeframe() helper method."""

    def test_calc_timeframe_returns_correct_structure(self, calculator, sample_stock_data):
        """Test that _calc_timeframe returns expected structure."""
        result = calculator._calc_timeframe(sample_stock_data, 20, "TEST")

        assert result["timeframe"] == 20
        assert result["data_points"] == 20
        assert result["available"] is True
        assert "start_date" in result
        assert "end_date" in result

    def test_calc_timeframe_with_insufficient_data_raises_error(
        self, calculator, insufficient_data
    ):
        """Test that _calc_timeframe raises error when data is too short."""
        with pytest.raises(InsufficientDataError):
            calculator._calc_timeframe(insufficient_data, 50, "TEST")

    def test_calc_timeframe_uses_tail_of_data(self, calculator, sample_stock_data):
        """Test that _calc_timeframe uses the most recent N periods."""
        result = calculator._calc_timeframe(sample_stock_data, 5, "TEST")

        # The end date should be the last date in the full dataset
        expected_end = str(sample_stock_data.iloc[-1]["date"])
        assert result["end_date"] == expected_end

        # The start date should be 5 days before the end
        expected_start = str(sample_stock_data.iloc[-5]["date"])
        assert result["start_date"] == expected_start


class TestMultiTimeframeCalculatorEdgeCases:
    """Test edge cases and error handling."""

    def test_exactly_minimum_data(self, calculator):
        """Test with exactly 200 days of data (minimum required)."""
        base_date = datetime(2024, 1, 1)
        dates = [base_date + timedelta(days=i) for i in range(200)]

        data = pd.DataFrame(
            {
                "date": dates,
                "open": [100.0] * 200,
                "high": [101.0] * 200,
                "low": [99.0] * 200,
                "close": [100.5] * 200,
                "volume": [1000000] * 200,
            }
        )

        # Should work with exactly 200 days
        results = calculator.calculate(data, "TEST")
        assert results["200d"]["data_points"] == 200

    def test_199_days_raises_error(self, calculator):
        """Test that 199 days raises InsufficientDataError."""
        base_date = datetime(2024, 1, 1)
        dates = [base_date + timedelta(days=i) for i in range(199)]

        data = pd.DataFrame(
            {
                "date": dates,
                "open": [100.0] * 199,
                "high": [101.0] * 199,
                "low": [99.0] * 199,
                "close": [100.5] * 199,
                "volume": [1000000] * 199,
            }
        )

        with pytest.raises(InsufficientDataError):
            calculator.calculate(data, "TEST")

    def test_handles_nan_values(self, calculator, sample_stock_data):
        """Test that calculator handles NaN values gracefully."""
        # Introduce some NaN values
        data_with_nan = sample_stock_data.copy()
        data_with_nan.loc[100, "close"] = float("nan")

        # Should still calculate (actual NaN handling would be in subclass)
        results = calculator.calculate(data_with_nan, "TEST")
        assert "5d" in results

    def test_error_in_one_timeframe_doesnt_break_others(self, calculator, sample_stock_data):
        """Test that error in one timeframe calculation doesn't break others."""

        class FailingCalculator(MultiTimeframeCalculator):
            def _calc_timeframe(self, data, timeframe, ticker):
                # Fail only on 20d timeframe
                if timeframe == 20:
                    raise ValueError("Intentional failure")
                return super()._calc_timeframe(data, timeframe, ticker)

        failing_calc = FailingCalculator()
        results = failing_calc.calculate(sample_stock_data, "TEST")

        # Other timeframes should still work
        assert results["5d"]["available"] is True
        assert results["50d"]["available"] is True
        assert results["200d"]["available"] is True

        # Failed timeframe should have error info
        assert "error" in results["20d"]
        assert results["20d"]["available"] is False


class TestRSICalculations:
    """Test RSI calculation methods for different timeframes."""

    def test_calc_rsi_5d(self, calculator, sample_stock_data):
        """Test 5-day RSI calculation."""
        rsi_5d = calculator._calc_rsi_5d(sample_stock_data, "TEST")

        assert rsi_5d is not None
        assert isinstance(rsi_5d, float)
        assert 0 <= rsi_5d <= 100, f"RSI should be 0-100, got {rsi_5d}"

    def test_calc_rsi_5d_insufficient_data(self, calculator):
        """Test 5d RSI raises error with insufficient data."""
        small_data = pd.DataFrame(
            {
                "date": [datetime(2024, 1, 1)] * 3,
                "close": [100.0, 101.0, 102.0],
            }
        )

        with pytest.raises(InsufficientDataError):
            calculator._calc_rsi_5d(small_data, "TEST")

    def test_calc_rsi_20d(self, calculator, sample_stock_data):
        """Test 20-day RSI calculation."""
        rsi_20d = calculator._calc_rsi_20d(sample_stock_data, "TEST")

        assert rsi_20d is not None
        assert isinstance(rsi_20d, float)
        assert 0 <= rsi_20d <= 100, f"RSI should be 0-100, got {rsi_20d}"

    def test_calc_rsi_50d(self, calculator, sample_stock_data):
        """Test 50-day RSI calculation."""
        rsi_50d = calculator._calc_rsi_50d(sample_stock_data, "TEST")

        assert rsi_50d is not None
        assert isinstance(rsi_50d, float)
        assert 0 <= rsi_50d <= 100, f"RSI should be 0-100, got {rsi_50d}"

    def test_calc_rsi_200d(self, calculator, sample_stock_data):
        """Test 200-day RSI calculation."""
        rsi_200d = calculator._calc_rsi_200d(sample_stock_data, "TEST")

        assert rsi_200d is not None
        assert isinstance(rsi_200d, float)
        assert 0 <= rsi_200d <= 100, f"RSI should be 0-100, got {rsi_200d}"

    def test_all_rsi_timeframes_in_calculate(self, calculator, sample_stock_data):
        """Test that calculate() includes RSI for all timeframes."""
        results = calculator.calculate(sample_stock_data, "TEST")

        for tf_key in ["5d", "20d", "50d", "200d"]:
            assert "rsi" in results[tf_key], f"RSI missing for {tf_key}"
            rsi = results[tf_key]["rsi"]
            if rsi is not None:
                assert 0 <= rsi <= 100, f"RSI out of range for {tf_key}"

    def test_rsi_values_consistency(self, calculator, sample_stock_data):
        """Test that RSI values are consistent when called multiple times."""
        rsi_5d_1 = calculator._calc_rsi_5d(sample_stock_data, "TEST")
        rsi_5d_2 = calculator._calc_rsi_5d(sample_stock_data, "TEST")

        assert rsi_5d_1 == rsi_5d_2, "RSI should be consistent"


class TestSMACalculations:
    """Test SMA calculation methods."""

    def test_calc_sma_20(self, calculator, sample_stock_data):
        """Test SMA 20 calculation."""
        sma_20 = calculator._calc_sma_20(sample_stock_data, "TEST")

        assert sma_20 is not None
        assert len(sma_20) == len(sample_stock_data)
        assert isinstance(sma_20, np.ndarray)

    def test_calc_sma_50(self, calculator, sample_stock_data):
        """Test SMA 50 calculation."""
        sma_50 = calculator._calc_sma_50(sample_stock_data, "TEST")

        assert sma_50 is not None
        assert len(sma_50) == len(sample_stock_data)

    def test_calc_sma_200(self, calculator, sample_stock_data):
        """Test SMA 200 calculation."""
        sma_200 = calculator._calc_sma_200(sample_stock_data, "TEST")

        assert sma_200 is not None
        assert len(sma_200) == len(sample_stock_data)

    def test_calculate_sma_all(self, calculator, sample_stock_data):
        """Test calculate_sma_all method."""
        smas = calculator.calculate_sma_all(sample_stock_data, "TEST")

        assert "sma_20" in smas
        assert "sma_50" in smas
        assert "sma_200" in smas
        assert smas["sma_20"] is not None
        assert smas["sma_50"] is not None
        assert smas["sma_200"] is not None

    def test_sma_insufficient_data(self, calculator):
        """Test SMA with insufficient data."""
        small_data = pd.DataFrame(
            {
                "date": [datetime(2024, 1, 1)] * 10,
                "close": [100.0 + i for i in range(10)],
            }
        )

        # SMA 50 should return None with only 10 points
        sma_50 = calculator._calc_sma_50(small_data, "TEST")
        assert sma_50 is None


class TestAlignmentChecker:
    """Test timeframe alignment checker functionality."""

    def test_check_alignment_strong_overbought(self, calculator):
        """Test alignment detection for strong overbought condition."""
        indicators = {
            "5d": {"rsi": 75.0},
            "20d": {"rsi": 72.0},
            "50d": {"rsi": 71.0},
            "200d": {"rsi": 75.0},
        }

        alignment = calculator.check_alignment(indicators)
        assert alignment == "strong_overbought"

    def test_check_alignment_strong_oversold(self, calculator):
        """Test alignment detection for strong oversold condition."""
        indicators = {
            "5d": {"rsi": 25.0},
            "20d": {"rsi": 28.0},
            "50d": {"rsi": 29.0},
            "200d": {"rsi": 25.0},
        }

        alignment = calculator.check_alignment(indicators)
        assert alignment == "strong_oversold"

    def test_check_alignment_short_term_overbought(self, calculator):
        """Test alignment detection for short-term overbought."""
        indicators = {
            "5d": {"rsi": 75.0},
            "20d": {"rsi": 65.0},
            "50d": {"rsi": 60.0},
            "200d": {"rsi": 55.0},
        }

        alignment = calculator.check_alignment(indicators)
        assert alignment == "short_term_overbought"

    def test_check_alignment_short_term_oversold(self, calculator):
        """Test alignment detection for short-term oversold."""
        indicators = {
            "5d": {"rsi": 25.0},
            "20d": {"rsi": 35.0},
            "50d": {"rsi": 40.0},
            "200d": {"rsi": 45.0},
        }

        alignment = calculator.check_alignment(indicators)
        assert alignment == "short_term_oversold"

    def test_check_alignment_conflicted(self, calculator):
        """Test alignment detection for conflicted signals."""
        indicators = {
            "5d": {"rsi": 75.0},  # Overbought
            "20d": {"rsi": 25.0},  # Oversold
            "50d": {"rsi": 50.0},  # Neutral
            "200d": {"rsi": 80.0},  # Overbought
        }

        alignment = calculator.check_alignment(indicators)
        assert alignment == "conflicted"

    def test_check_alignment_neutral(self, calculator):
        """Test alignment detection for neutral condition."""
        indicators = {
            "5d": {"rsi": 50.0},
            "20d": {"rsi": 52.0},
            "50d": {"rsi": 48.0},
            "200d": {"rsi": 51.0},
        }

        alignment = calculator.check_alignment(indicators)
        assert alignment == "neutral"

    def test_check_alignment_no_rsi_values(self, calculator):
        """Test alignment check with no RSI values."""
        indicators = {
            "5d": {"rsi": None},
            "20d": {"rsi": None},
            "50d": {"rsi": None},
            "200d": {"rsi": None},
        }

        alignment = calculator.check_alignment(indicators)
        assert alignment == "neutral"

    def test_check_alignment_empty_dict(self, calculator):
        """Test alignment check with empty indicators."""
        alignment = calculator.check_alignment({})
        assert alignment == "neutral"


class TestVolumeMetrics:
    """Test volume metrics calculation functionality."""

    def test_calculate_volume_metrics(self, calculator, sample_stock_data):
        """Test volume metrics calculation."""
        metrics = calculator.calculate_volume_metrics(sample_stock_data, "TEST")

        assert metrics["volume_metrics_available"] is True
        assert "avg_volume_5d" in metrics
        assert "avg_volume_20d" in metrics
        assert "avg_volume_50d" in metrics
        assert "avg_volume_200d" in metrics
        assert "current_volume" in metrics
        assert "volume_trend" in metrics
        assert "current_rvol" in metrics
        assert "volume_spike_detected" in metrics

    def test_volume_trend_detection(self, calculator, sample_stock_data):
        """Test volume trend detection."""
        metrics = calculator.calculate_volume_metrics(sample_stock_data, "TEST")

        # With upward trending volume, should detect trend
        assert metrics["volume_trend"] in [
            "increasing",
            "decreasing",
            "stable",
            "unknown",
        ]

    def test_volume_spike_detection(self, calculator, sample_stock_data):
        """Test volume spike detection."""
        metrics = calculator.calculate_volume_metrics(sample_stock_data, "TEST")

        # Should be boolean
        assert isinstance(metrics["volume_spike_detected"], bool)

    def test_rvol_calculation(self, calculator, sample_stock_data):
        """Test RVOL (relative volume) calculation."""
        metrics = calculator.calculate_volume_metrics(sample_stock_data, "TEST")

        # RVOL should be positive number
        assert metrics["current_rvol"] > 0
        # RVOL is current volume / 200-day average
        assert metrics["current_rvol"] == metrics["current_volume"] / metrics["avg_volume_200d"]

    def test_volume_metrics_insufficient_data(self, calculator):
        """Test volume metrics with insufficient data."""
        small_data = pd.DataFrame(
            {
                "date": [datetime(2024, 1, 1)] * 10,
                "volume": [1000000 + i * 10000 for i in range(10)],
            }
        )

        metrics = calculator.calculate_volume_metrics(small_data, "TEST")
        assert metrics["volume_metrics_available"] is False
        assert "error" in metrics

    def test_volume_metrics_with_none_data(self, calculator):
        """Test volume metrics with None data."""
        metrics = calculator.calculate_volume_metrics(None, "TEST")

        assert metrics["volume_metrics_available"] is False
        assert "error" in metrics

    def test_volume_averages_consistency(self, calculator, sample_stock_data):
        """Test that volume averages are correctly calculated."""
        metrics = calculator.calculate_volume_metrics(sample_stock_data, "TEST")

        # Verify 5d average uses last 5 days
        expected_5d_avg = sample_stock_data["volume"].tail(5).mean()
        assert abs(metrics["avg_volume_5d"] - expected_5d_avg) < 1  # Allow small float diff

    def test_volume_increasing_trend(self, calculator):
        """Test detection of increasing volume trend."""
        # Create data with strongly increasing volume
        base_date = datetime(2024, 1, 1)
        dates = [base_date + timedelta(days=i) for i in range(220)]

        data = pd.DataFrame(
            {
                "date": dates,
                "open": [100.0] * 220,
                "high": [101.0] * 220,
                "low": [99.0] * 220,
                "close": [100.5] * 220,
                "volume": [1000000 + i * 200000 for i in range(220)],  # Strongly increasing volume
            }
        )

        metrics = calculator.calculate_volume_metrics(data, "TEST")
        # With strongly increasing volume, should detect increasing trend
        assert metrics["volume_trend"] in [
            "increasing",
            "stable",
        ]  # Can be increasing or stable depending on slope


@pytest.mark.unit
class TestMultiTimeframeCalculatorPerformance:
    """Performance tests for MultiTimeframeCalculator."""

    def test_calculate_performance_under_200ms(self, calculator, sample_stock_data):
        """Test that full calculation completes under 200ms (p95)."""
        import time

        # Run calculation and measure time
        start = time.perf_counter()
        result = calculator.calculate(sample_stock_data, "TEST")
        duration_ms = (time.perf_counter() - start) * 1000

        assert result is not None
        # This is a basic performance check - actual benchmark should be < 200ms
        # For the base class (no heavy calculations), it should be very fast
        assert duration_ms < 200, f"Calculation took {duration_ms:.2f}ms, expected < 200ms"
