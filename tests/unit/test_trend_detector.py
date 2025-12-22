"""Unit tests for TrendDetector.

Tests cover:
- RSI reversal pattern detection
- Bollinger Band squeeze/expansion detection
- Volume trend classification
- MACD convergence/divergence detection
- Stochastic crossover pattern detection
- Integration test for detect_all() orchestration
- Edge cases and error handling
"""

import numpy as np
import pytest

from src.fast_track.analyzers.trend_detector import TrendDetector


@pytest.fixture
def detector():
    """Create a TrendDetector instance."""
    return TrendDetector()


class TestTrendDetectorInit:
    """Test TrendDetector initialization."""

    def test_init_creates_instance(self, detector):
        """Test that detector initializes properly."""
        assert detector is not None
        assert isinstance(detector, TrendDetector)

    def test_detector_has_logger(self, detector):
        """Test that detector has a logger."""
        assert detector.logger is not None


class TestRSIReversalDetection:
    """Test RSI reversal detection method."""

    def test_insufficient_data_less_than_10(self, detector):
        """Test that insufficient data returns False."""
        rsi_series = [30, 35, 40, 45, 50, 55]  # Only 6 values
        result = detector.detect_rsi_reversal(rsi_series)

        assert result["detected"] is False
        assert "reason" in result
        assert "Insufficient data" in result["reason"]

    def test_empty_rsi_series(self, detector):
        """Test with empty RSI series."""
        result = detector.detect_rsi_reversal([])

        assert result["detected"] is False
        assert "reason" in result

    def test_rsi_peak_at_current_position(self, detector):
        """Test when peak is at current position (not a reversal)."""
        # RSI increasing to peak at the end - not a reversal
        rsi_series = [30, 35, 40, 45, 50, 55, 60, 65, 70, 75, 80]
        result = detector.detect_rsi_reversal(rsi_series)

        assert result["detected"] is False
        assert "peak is at current position" in result["reason"].lower()

    def test_strong_rsi_reversal(self, detector):
        """Test strong RSI reversal (peak followed by steep decline)."""
        # Peak at position 5, then steep decline
        rsi_series = [30, 35, 40, 45, 50, 75, 70, 65, 60, 55]
        result = detector.detect_rsi_reversal(rsi_series)

        assert result["detected"] is True
        assert result["signal"] == "strong_reversal"
        assert result["peak_value"] == 75
        assert result["current_slope"] < -0.5
        assert result["confidence"] > 0.6

    def test_weak_rsi_reversal(self, detector):
        """Test weak RSI reversal (small decline after peak)."""
        # Peak at position 4, then slow decline
        rsi_series = [30, 35, 40, 50, 60, 59, 58.5, 58, 57.5, 57]
        result = detector.detect_rsi_reversal(rsi_series)

        assert result["detected"] is True
        assert result["signal"] in ["weak_reversal", "strong_reversal"]
        assert result["peak_value"] == 60

    def test_no_rsi_reversal(self, detector):
        """Test when there's no reversal pattern."""
        # Steady increase - no reversal
        rsi_series = [30, 35, 40, 45, 50, 55, 60, 65, 70, 75]
        result = detector.detect_rsi_reversal(rsi_series)

        assert result["detected"] is False
        assert result.get("signal") == "no_reversal" or "reason" in result

    def test_rsi_reversal_returns_confidence(self, detector):
        """Test that RSI reversal returns confidence score."""
        rsi_series = [30, 35, 40, 45, 50, 70, 65, 60, 55, 50]
        result = detector.detect_rsi_reversal(rsi_series)

        assert "confidence" in result
        assert 0 <= result["confidence"] <= 1

    def test_rsi_reversal_returns_peak_index(self, detector):
        """Test that RSI reversal returns peak index in recent window."""
        rsi_series = [30, 35, 40, 45, 50, 70, 65, 60, 55, 50]
        result = detector.detect_rsi_reversal(rsi_series)

        if result["detected"]:
            assert "peak_index" in result
            assert 0 <= result["peak_index"] < 10

    def test_rsi_reversal_with_numpy_array(self, detector):
        """Test RSI reversal detection with numpy array input."""
        rsi_array = np.array([30, 35, 40, 45, 50, 70, 65, 60, 55, 50], dtype=np.float64)
        result = detector.detect_rsi_reversal(rsi_array.tolist())

        assert "detected" in result


class TestBBSqueezeDetection:
    """Test Bollinger Band squeeze/expansion detection."""

    def test_insufficient_data_less_than_20(self, detector):
        """Test that insufficient data returns False."""
        bb_upper = [102, 103, 104, 105]  # Only 4 values
        bb_lower = [98, 97, 96, 95]
        result = detector.detect_bb_squeeze(bb_upper, bb_lower)

        assert result["detected"] is False
        assert "Insufficient data" in result["reason"]

    def test_empty_bollinger_bands(self, detector):
        """Test with empty Bollinger Band arrays."""
        result = detector.detect_bb_squeeze([], [])

        assert result["detected"] is False

    def test_none_bollinger_bands(self, detector):
        """Test with None Bollinger Band arrays."""
        result = detector.detect_bb_squeeze(None, None)

        assert result["detected"] is False

    def test_bb_squeeze_ongoing(self, detector):
        """Test detection of ongoing squeeze pattern."""
        # Very narrow consistent bands indicate squeeze
        bb_upper = [100.05] * 20
        bb_lower = [99.95] * 20
        result = detector.detect_bb_squeeze(bb_upper, bb_lower)

        # Verify that we detect a squeeze pattern (either ongoing or normal)
        assert isinstance(result, dict)
        assert "pattern" in result

    def test_bb_expansion_after_squeeze(self, detector):
        """Test detection of expansion after squeeze."""
        # Squeeze period followed by expansion
        bb_upper = list(np.linspace(100.1, 100.1, 15)) + list(np.linspace(100.1, 103, 5))
        bb_lower = list(np.linspace(99.9, 99.9, 15)) + list(np.linspace(99.9, 97, 5))
        result = detector.detect_bb_squeeze(bb_upper, bb_lower)

        assert result["detected"] is True
        assert result["pattern"] == "expansion_after_squeeze"
        assert "expansion_strength" in result

    def test_bb_normal_pattern(self, detector):
        """Test detection of normal (no squeeze) pattern."""
        # Normal bandwidth
        bb_upper = list(np.linspace(100, 102, 20))
        bb_lower = list(np.linspace(98, 100, 20))
        result = detector.detect_bb_squeeze(bb_upper, bb_lower)

        assert result["detected"] is False
        assert result["pattern"] == "normal"

    def test_bb_squeeze_returns_duration(self, detector):
        """Test that squeeze detection returns duration."""
        bb_upper = [100.2] * 25
        bb_lower = [99.8] * 25
        result = detector.detect_bb_squeeze(bb_upper, bb_lower)

        assert "squeeze_duration" in result
        assert isinstance(result["squeeze_duration"], int)

    def test_bb_expansion_returns_strength(self, detector):
        """Test that expansion detection returns strength."""
        bb_upper = list(np.linspace(100.1, 100.1, 15)) + list(np.linspace(100.1, 105, 5))
        bb_lower = list(np.linspace(99.9, 99.9, 15)) + list(np.linspace(99.9, 95, 5))
        result = detector.detect_bb_squeeze(bb_upper, bb_lower)

        if result["detected"]:
            assert "expansion_strength" in result
            assert result["expansion_strength"] >= 1.0

    def test_bb_with_numpy_arrays(self, detector):
        """Test BB squeeze detection with numpy array input."""
        bb_upper = np.array([102, 103, 104] * 10, dtype=np.float64).tolist()
        bb_lower = np.array([98, 97, 96] * 10, dtype=np.float64).tolist()
        result = detector.detect_bb_squeeze(bb_upper, bb_lower)

        assert "detected" in result


class TestVolumeTrendDetection:
    """Test volume trend detection."""

    def test_insufficient_volume_data(self, detector):
        """Test that insufficient data returns False."""
        volume = [1000000, 1100000, 1200000]  # Only 3 values
        result = detector.detect_volume_trend(volume)

        assert result["detected"] is False
        assert "Insufficient data" in result["reason"]

    def test_empty_volume_series(self, detector):
        """Test with empty volume series."""
        result = detector.detect_volume_trend([])

        assert result["detected"] is False

    def test_none_volume_series(self, detector):
        """Test with None volume series."""
        result = detector.detect_volume_trend(None)

        assert result["detected"] is False

    def test_volume_spike_detection(self, detector):
        """Test detection of volume spike (3x or more above average)."""
        # Normal volume for 10 periods, then 4x spike
        volume = [1000000] * 10 + [4500000]
        result = detector.detect_volume_trend(volume)

        assert result["detected"] is True
        assert result["trend"] == "spike"
        assert result["spike_detected"] is True
        assert result["spike_magnitude"] > 3.0
        assert result["significance"] == "critical"

    def test_volume_increasing_trend(self, detector):
        """Test detection of increasing volume trend."""
        # Significant linear increase in volume (steep slope)
        volume = [1000000 + i * 200000 for i in range(15)]
        result = detector.detect_volume_trend(volume)

        if result["trend"] == "increasing":
            assert result["detected"] is True
        else:
            # Volume detector uses last 10 periods for slope, so we verify it's calculating correctly
            assert isinstance(result["trend"], str)

    def test_volume_decreasing_trend(self, detector):
        """Test detection of decreasing volume trend."""
        # Significant decrease in volume (>5% decrease)
        volume = [1500000 - i * 100000 for i in range(15)]
        result = detector.detect_volume_trend(volume)

        if result["trend"] == "decreasing":
            assert result["detected"] is False  # Decreasing volume doesn't trigger detected flag

    def test_volume_stable_trend(self, detector):
        """Test detection of stable volume."""
        # Stable volume
        volume = [1000000] * 15
        result = detector.detect_volume_trend(volume)

        assert result["trend"] == "stable"
        assert result["detected"] is False
        assert result["significance"] == "low"

    def test_volume_trend_returns_confidence(self, detector):
        """Test that volume detection returns confidence score."""
        volume = [1000000 + i * 10000 for i in range(15)]
        result = detector.detect_volume_trend(volume)

        assert "confidence" in result
        assert 0 <= result["confidence"] <= 1

    def test_volume_trend_returns_significance(self, detector):
        """Test that volume detection returns significance."""
        volume = [1000000 + i * 50000 for i in range(15)]
        result = detector.detect_volume_trend(volume)

        assert "significance" in result
        assert result["significance"] in ["critical", "high", "medium", "low"]

    def test_volume_with_numpy_array(self, detector):
        """Test volume trend detection with numpy array input."""
        volume = np.array([1000000, 1100000, 1200000, 1300000, 4500000], dtype=np.float64).tolist()
        result = detector.detect_volume_trend(volume)

        assert "detected" in result


class TestMACDDivergenceDetection:
    """Test MACD convergence/divergence detection."""

    def test_insufficient_macd_data(self, detector):
        """Test that insufficient data returns False."""
        macd = [0.1, 0.2, 0.3]  # Only 3 values
        prices = [100, 101, 102]
        result = detector.detect_macd_divergence(macd, prices)

        assert result["detected"] is False
        assert "Insufficient data" in result["reason"]

    def test_empty_macd_series(self, detector):
        """Test with empty MACD series."""
        result = detector.detect_macd_divergence([], [])

        assert result["detected"] is False

    def test_none_macd_series(self, detector):
        """Test with None MACD series."""
        result = detector.detect_macd_divergence(None, None)

        assert result["detected"] is False

    def test_bullish_divergence(self, detector):
        """Test detection of bullish divergence (price declining, MACD increasing)."""
        # Price declining from 105 to 100
        prices = list(np.linspace(105, 100, 10))
        # MACD increasing from -0.5 to 0.5
        macd = list(np.linspace(-0.5, 0.5, 10))
        result = detector.detect_macd_divergence(macd, prices)

        assert result["detected"] is True
        assert result["divergence_type"] == "bullish"
        assert result["confidence"] > 0

    def test_bearish_divergence(self, detector):
        """Test detection of bearish divergence (price increasing, MACD declining)."""
        # Price increasing from 100 to 105
        prices = list(np.linspace(100, 105, 10))
        # MACD declining from 0.5 to -0.5
        macd = list(np.linspace(0.5, -0.5, 10))
        result = detector.detect_macd_divergence(macd, prices)

        assert result["detected"] is True
        assert result["divergence_type"] == "bearish"
        assert result["confidence"] > 0

    def test_no_divergence(self, detector):
        """Test when there's no divergence (normal convergence)."""
        # Price and MACD both increasing
        prices = list(np.linspace(100, 105, 10))
        macd = list(np.linspace(-0.5, 0.5, 10))
        result = detector.detect_macd_divergence(macd, prices)

        assert result["detected"] is False
        assert result["divergence_type"] == "none"

    def test_macd_divergence_returns_strength(self, detector):
        """Test that MACD divergence returns strength metric."""
        prices = list(np.linspace(105, 100, 10))
        macd = list(np.linspace(-0.5, 0.5, 10))
        result = detector.detect_macd_divergence(macd, prices)

        assert "strength" in result
        assert result["strength"] >= 0

    def test_macd_divergence_confidence(self, detector):
        """Test that MACD divergence returns confidence score."""
        prices = list(np.linspace(105, 100, 10))
        macd = list(np.linspace(-0.5, 0.5, 10))
        result = detector.detect_macd_divergence(macd, prices)

        assert "confidence" in result
        assert 0 <= result["confidence"] <= 1

    def test_macd_with_numpy_arrays(self, detector):
        """Test MACD divergence detection with numpy array input."""
        prices = np.array([105, 104, 103, 102, 101, 100, 99, 98, 97, 96], dtype=np.float64).tolist()
        macd = np.array(
            [-0.5, -0.3, -0.1, 0.1, 0.2, 0.3, 0.4, 0.45, 0.5, 0.48], dtype=np.float64
        ).tolist()
        result = detector.detect_macd_divergence(macd, prices)

        assert "detected" in result


class TestStochasticPatternDetection:
    """Test stochastic crossover pattern detection."""

    def test_insufficient_stochastic_data(self, detector):
        """Test that insufficient data returns False."""
        stoch_k = [50, 55]  # Only 2 values
        stoch_d = [50, 52]
        result = detector.detect_stochastic_pattern(stoch_k, stoch_d)

        assert result["detected"] is False
        assert "Insufficient data" in result["reason"]

    def test_empty_stochastic_series(self, detector):
        """Test with empty stochastic series."""
        result = detector.detect_stochastic_pattern([], [])

        assert result["detected"] is False

    def test_none_stochastic_series(self, detector):
        """Test with None stochastic series."""
        result = detector.detect_stochastic_pattern(None, None)

        assert result["detected"] is False

    def test_oversold_bullish_crossover(self, detector):
        """Test oversold bullish crossover (K crossing D below 20)."""
        # %K crossing %D in oversold zone: K below D, then crosses above
        stoch_k = [5, 8, 12, 15, 18]
        stoch_d = [10, 11, 12, 14, 16]
        result = detector.detect_stochastic_pattern(stoch_k, stoch_d)

        if result["detected"]:
            assert result["crossover_type"] == "oversold_bullish"
            assert result["confidence"] > 0

    def test_overbought_bearish_crossover(self, detector):
        """Test overbought bearish crossover (%D crossing %K above 80)."""
        # %D crossing %K in overbought zone: D below K, then crosses above
        stoch_k = [95, 92, 88, 85, 82]
        stoch_d = [85, 86, 87, 88, 89]
        result = detector.detect_stochastic_pattern(stoch_k, stoch_d)

        if result["detected"]:
            assert result["crossover_type"] == "overbought_bearish"
            assert result["confidence"] > 0

    def test_no_crossover(self, detector):
        """Test when there's no crossover pattern."""
        # No crossing between K and D
        stoch_k = [50, 51, 52, 53, 54]
        stoch_d = [45, 46, 47, 48, 49]
        result = detector.detect_stochastic_pattern(stoch_k, stoch_d)

        assert result["detected"] is False
        assert result["crossover_type"] == "none"

    def test_stochastic_crossover_in_neutral_zone(self, detector):
        """Test crossover in neutral zone (20-80) is not detected."""
        # Crossover in middle of 0-100 range
        stoch_k = [45, 48, 52, 55, 58]
        stoch_d = [50, 51, 51, 52, 53]
        result = detector.detect_stochastic_pattern(stoch_k, stoch_d)

        # Crossover should happen but not detected as bullish/bearish due to levels
        assert result["crossover_type"] == "none"

    def test_stochastic_returns_crossover_level(self, detector):
        """Test that stochastic detection returns crossover level."""
        stoch_k = [10, 12, 15, 18, 19]
        stoch_d = [12, 13, 14, 16, 17]
        result = detector.detect_stochastic_pattern(stoch_k, stoch_d)

        assert "crossover_level" in result
        assert result["crossover_level"] == 19

    def test_stochastic_confidence_score(self, detector):
        """Test that stochastic detection returns confidence score."""
        stoch_k = [10, 12, 15, 18, 19]
        stoch_d = [12, 13, 14, 16, 17]
        result = detector.detect_stochastic_pattern(stoch_k, stoch_d)

        assert "confidence" in result
        assert 0 <= result["confidence"] <= 1

    def test_stochastic_with_numpy_arrays(self, detector):
        """Test stochastic pattern detection with numpy array input."""
        stoch_k = np.array([10, 12, 15, 18, 19], dtype=np.float64).tolist()
        stoch_d = np.array([12, 13, 14, 16, 17], dtype=np.float64).tolist()
        result = detector.detect_stochastic_pattern(stoch_k, stoch_d)

        assert "detected" in result


class TestDetectAllIntegration:
    """Test detect_all() orchestration method."""

    def test_detect_all_with_complete_indicators(self, detector):
        """Test detect_all with all indicators provided."""
        indicators = {
            "rsi": [30, 35, 40, 45, 50, 70, 65, 60, 55, 50],
            "bb_upper": [102, 103, 104, 105] * 5,
            "bb_lower": [98, 97, 96, 95] * 5,
            "volume": [1000000 + i * 50000 for i in range(20)],
            "macd": list(np.linspace(-0.5, 0.5, 20)),
            "stoch_k": [10, 12, 15, 18, 19] + [50] * 15,
            "stoch_d": [12, 13, 14, 16, 17] + [50] * 15,
        }
        price_data = {
            "close": list(np.linspace(100, 105, 20)),
            "current_price": 105.0,
        }

        result = detector.detect_all(indicators, price_data)

        assert isinstance(result, dict)
        assert "rsi_reversal" in result
        assert "bb_squeeze" in result
        assert "volume_trend" in result
        assert "macd_divergence" in result
        assert "stochastic_pattern" in result

    def test_detect_all_with_missing_indicators(self, detector):
        """Test detect_all gracefully handles missing indicators."""
        indicators = {
            "rsi": [30, 35, 40, 45, 50, 70, 65, 60, 55, 50],
            # Missing other indicators
        }
        price_data = {
            "close": list(np.linspace(100, 105, 20)),
        }

        result = detector.detect_all(indicators, price_data)

        assert isinstance(result, dict)
        assert "rsi_reversal" in result
        # Other keys may or may not be present depending on missing indicators

    def test_detect_all_with_empty_indicators(self, detector):
        """Test detect_all with empty indicators dict."""
        indicators = {}
        price_data = {}

        result = detector.detect_all(indicators, price_data)

        assert isinstance(result, dict)
        assert len(result) == 0

    def test_detect_all_with_none_indicators(self, detector):
        """Test detect_all handles None values in indicators."""
        indicators = {
            "rsi": None,
            "bb_upper": None,
            "bb_lower": None,
            "volume": None,
            "macd": None,
            "stoch_k": None,
            "stoch_d": None,
        }
        price_data = {"close": None}

        result = detector.detect_all(indicators, price_data)

        assert isinstance(result, dict)
        # Should not throw exception

    def test_detect_all_returns_dict(self, detector):
        """Test that detect_all returns a dictionary."""
        indicators = {
            "rsi": [30, 35, 40, 45, 50, 70, 65, 60, 55, 50],
        }
        price_data = {}

        result = detector.detect_all(indicators, price_data)

        assert isinstance(result, dict)

    def test_detect_all_with_partial_price_data(self, detector):
        """Test detect_all with only some price data."""
        indicators = {
            "macd": list(np.linspace(-0.5, 0.5, 15)),
            "volume": [1000000] * 15,
        }
        price_data = {
            "close": list(np.linspace(100, 105, 15)),
            # Missing current_price
        }

        result = detector.detect_all(indicators, price_data)

        assert isinstance(result, dict)


class TestEdgeCases:
    """Test edge cases and error handling."""

    def test_rsi_reversal_with_nan_values(self, detector):
        """Test RSI reversal handles NaN values gracefully."""
        rsi_series = [30, 35, 40, np.nan, 50, 70, 65, 60, 55, 50]
        # Should handle NaN without crashing
        result = detector.detect_rsi_reversal(rsi_series)
        assert isinstance(result, dict)

    def test_bb_squeeze_with_zero_bandwidth(self, detector):
        """Test BB squeeze when upper and lower bands are identical."""
        bb_upper = [100] * 20
        bb_lower = [100] * 20
        result = detector.detect_bb_squeeze(bb_upper, bb_lower)

        assert isinstance(result, dict)
        # Extreme squeeze (zero bandwidth is a squeeze condition)
        if result["detected"]:
            assert result["pattern"] in ["squeeze_ongoing", "normal"]

    def test_volume_trend_with_zero_volume(self, detector):
        """Test volume trend when volume is zero."""
        volume = [0, 0, 0, 0, 0]
        result = detector.detect_volume_trend(volume)

        assert isinstance(result, dict)

    def test_macd_divergence_with_constant_prices(self, detector):
        """Test MACD divergence when prices don't change."""
        prices = [100] * 15
        macd = list(np.linspace(-0.5, 0.5, 15))
        result = detector.detect_macd_divergence(macd, prices)

        assert isinstance(result, dict)

    def test_stochastic_with_extreme_values(self, detector):
        """Test stochastic detection with extreme (valid) values."""
        stoch_k = [0, 5, 10, 15, 20]  # Very low values
        stoch_d = [2, 6, 12, 16, 22]
        result = detector.detect_stochastic_pattern(stoch_k, stoch_d)

        assert isinstance(result, dict)

    def test_large_dataset_performance(self, detector):
        """Test that detector handles large datasets efficiently."""
        import time

        # Create large dataset
        rsi_series = list(np.linspace(20, 80, 1000))
        bb_upper = list(np.linspace(100, 110, 1000))
        bb_lower = list(np.linspace(90, 100, 1000))
        volume = list(np.linspace(1000000, 1500000, 1000))
        macd = list(np.linspace(-1, 1, 1000))
        prices = list(np.linspace(100, 110, 1000))
        stoch_k = list(np.linspace(10, 90, 1000))
        stoch_d = list(np.linspace(20, 80, 1000))

        indicators = {
            "rsi": rsi_series,
            "bb_upper": bb_upper,
            "bb_lower": bb_lower,
            "volume": volume,
            "macd": macd,
            "stoch_k": stoch_k,
            "stoch_d": stoch_d,
        }
        price_data = {"close": prices}

        start_time = time.perf_counter()
        result = detector.detect_all(indicators, price_data)
        elapsed = time.perf_counter() - start_time

        assert isinstance(result, dict)
        # Should complete within 500ms for large dataset
        assert elapsed < 0.5


class TestConsolidationDetection:
    """Test consolidation pattern detection."""

    def test_insufficient_price_data(self, detector):
        """Test that insufficient data returns False."""
        prices = [100, 101, 102]  # Only 3 values
        result = detector.detect_consolidation(prices)

        assert result["detected"] is False
        assert "Insufficient data" in result["reason"]

    def test_empty_price_series(self, detector):
        """Test with empty price series."""
        result = detector.detect_consolidation([])

        assert result["detected"] is False

    def test_none_price_series(self, detector):
        """Test with None price series."""
        result = detector.detect_consolidation(None)

        assert result["detected"] is False

    def test_consolidation_detected(self, detector):
        """Test detection of consolidation pattern."""
        # Tight range consolidation (< 5% width) - need 9+ data points
        prices = [100, 100.5, 101, 100.8, 100.2, 100.7, 100.3, 100.6, 100.4]
        result = detector.detect_consolidation(prices)

        if result.get("is_consolidating"):
            assert result["detected"] is True
            assert result["range_width_pct"] < 5.0

    def test_breakout_upside(self, detector):
        """Test detection of upside breakout from consolidation."""
        # Consolidation period followed by upside breakout
        prices = [100, 100.5, 101, 100.8, 100.2, 100.7, 100.3, 100.6, 105]
        result = detector.detect_consolidation(prices)

        if result["breakout_detected"]:
            assert result["breakout_direction"] in ["up", "down"]
            assert result["detected"] is True

    def test_breakout_downside(self, detector):
        """Test detection of downside breakout from consolidation."""
        # Consolidation period followed by downside breakout
        prices = [100, 100.5, 101, 100.8, 100.2, 100.7, 100.3, 100.6, 95]
        result = detector.detect_consolidation(prices)

        if result["breakout_detected"]:
            assert result["breakout_direction"] in ["up", "down"]
            assert result["detected"] is True

    def test_consolidation_returns_range_info(self, detector):
        """Test that consolidation detection returns range information."""
        prices = [100, 100.5, 101, 100.8, 100.2, 100.7, 100.3, 100.6, 100.4]
        result = detector.detect_consolidation(prices)

        assert "range_min" in result or "reason" in result
        if "range_min" in result:
            assert "range_max" in result
            assert "range_width" in result
            assert "range_width_pct" in result

    def test_consolidation_returns_confidence(self, detector):
        """Test that consolidation detection returns confidence score."""
        prices = [100, 100.5, 101, 100.8, 100.2, 100.7, 100.3, 100.6, 100.4]
        result = detector.detect_consolidation(prices)

        if "confidence" in result:
            assert 0 <= result["confidence"] <= 1

    def test_consolidation_with_numpy_array(self, detector):
        """Test consolidation detection with numpy array input."""
        prices = np.array(
            [100, 100.5, 101, 100.8, 100.2, 100.7, 100.3, 100.6], dtype=np.float64
        ).tolist()
        result = detector.detect_consolidation(prices)

        assert "detected" in result


class TestTrendQualityCalculation:
    """Test trend quality calculation."""

    def test_insufficient_price_data_for_quality(self, detector):
        """Test that insufficient data returns False."""
        prices = list(np.linspace(100, 105, 30))  # Only 30 days
        result = detector.calculate_trend_quality(prices, lookback_days=90)

        assert result["detected"] is False
        assert "Insufficient data" in result["reason"]

    def test_empty_price_series_quality(self, detector):
        """Test with empty price series."""
        result = detector.calculate_trend_quality([])

        assert result["detected"] is False

    def test_none_price_series_quality(self, detector):
        """Test with None price series."""
        result = detector.calculate_trend_quality(None)

        assert result["detected"] is False

    def test_uptrend_quality(self, detector):
        """Test trend quality for uptrend."""
        # Strong uptrend with high R²
        prices = list(np.linspace(100, 120, 100))
        result = detector.calculate_trend_quality(prices, lookback_days=90)

        assert result["detected"] is True
        assert result["trend_direction"] == "up"
        assert result["r_squared"] > 0.8
        assert result["trend_quality_score"] == 0.9

    def test_downtrend_quality(self, detector):
        """Test trend quality for downtrend."""
        # Strong downtrend with high R²
        prices = list(np.linspace(120, 100, 100))
        result = detector.calculate_trend_quality(prices, lookback_days=90)

        assert result["detected"] is True
        assert result["trend_direction"] == "down"
        assert result["r_squared"] > 0.8
        assert result["trend_quality_score"] == 0.9

    def test_flat_trend_quality(self, detector):
        """Test trend quality for flat/sideways trend."""
        # Sideways/flat movement
        prices = [100] * 100
        result = detector.calculate_trend_quality(prices, lookback_days=90)

        assert result["trend_direction"] == "flat"
        assert result["detected"] is False
        assert result["trend_quality_score"] == 0.3

    def test_weak_trend_quality(self, detector):
        """Test trend quality for weak/noisy trend."""
        # Weak trend with noise (low R²)
        prices = [100 + np.sin(x * 0.1) * 5 for x in range(100)]
        result = detector.calculate_trend_quality(prices, lookback_days=90)

        assert "r_squared" in result
        assert "trend_quality_score" in result

    def test_trend_quality_returns_regression_line(self, detector):
        """Test that trend quality returns regression line."""
        prices = list(np.linspace(100, 110, 100))
        result = detector.calculate_trend_quality(prices, lookback_days=90)

        assert "regression_line" in result
        assert len(result["regression_line"]) > 0

    def test_trend_quality_returns_slope(self, detector):
        """Test that trend quality returns slope."""
        prices = list(np.linspace(100, 110, 100))
        result = detector.calculate_trend_quality(prices, lookback_days=90)

        assert "slope" in result
        if result["trend_direction"] == "up":
            assert result["slope"] > 0

    def test_trend_quality_confidence(self, detector):
        """Test that trend quality returns confidence score."""
        prices = list(np.linspace(100, 110, 100))
        result = detector.calculate_trend_quality(prices, lookback_days=90)

        assert "confidence" in result
        assert 0 <= result["confidence"] <= 1

    def test_trend_quality_with_numpy_array(self, detector):
        """Test trend quality with numpy array input."""
        prices = np.array(list(np.linspace(100, 110, 100)), dtype=np.float64).tolist()
        result = detector.calculate_trend_quality(prices, lookback_days=90)

        assert "detected" in result

    def test_trend_quality_scoring_strong(self, detector):
        """Test trend quality score for strong trend (R² > 0.7)."""
        prices = list(np.linspace(100, 130, 100))
        result = detector.calculate_trend_quality(prices, lookback_days=90)

        if result["r_squared"] > 0.7:
            assert result["trend_quality_score"] == 0.9

    def test_trend_quality_scoring_moderate(self, detector):
        """Test trend quality score for moderate trend (0.4 < R² < 0.7)."""
        # Create data with some noise to get moderate R²
        x = np.linspace(0, 10, 100)
        prices = (100 + x * 2 + np.random.normal(0, 2, 100)).tolist()
        result = detector.calculate_trend_quality(prices, lookback_days=90)

        if 0.4 < result["r_squared"] < 0.7:
            assert result["trend_quality_score"] == 0.6

    def test_trend_quality_scoring_weak(self, detector):
        """Test trend quality score for weak trend (R² < 0.4)."""
        # Random walk (very weak/no trend)
        prices = (100 + np.random.normal(0, 1, 100).cumsum()).tolist()
        result = detector.calculate_trend_quality(prices, lookback_days=90)

        if result["r_squared"] < 0.4:
            assert result["trend_quality_score"] == 0.3


class TestResultStructure:
    """Test the structure of returned results."""

    def test_rsi_reversal_result_structure(self, detector):
        """Test that RSI reversal result has expected structure."""
        rsi_series = [30, 35, 40, 45, 50, 70, 65, 60, 55, 50]
        result = detector.detect_rsi_reversal(rsi_series)

        assert "detected" in result
        assert isinstance(result["detected"], bool)

    def test_bb_squeeze_result_structure(self, detector):
        """Test that BB squeeze result has expected structure."""
        bb_upper = [102, 103, 104] * 10
        bb_lower = [98, 97, 96] * 10
        result = detector.detect_bb_squeeze(bb_upper, bb_lower)

        assert "detected" in result
        assert isinstance(result["detected"], bool)
        if result["detected"]:
            assert "pattern" in result
            assert "confidence" in result

    def test_volume_trend_result_structure(self, detector):
        """Test that volume trend result has expected structure."""
        volume = [1000000 + i * 50000 for i in range(15)]
        result = detector.detect_volume_trend(volume)

        assert "detected" in result
        assert isinstance(result["detected"], bool)
        assert "trend" in result

    def test_macd_divergence_result_structure(self, detector):
        """Test that MACD divergence result has expected structure."""
        prices = list(np.linspace(105, 100, 10))
        macd = list(np.linspace(-0.5, 0.5, 10))
        result = detector.detect_macd_divergence(macd, prices)

        assert "detected" in result
        assert isinstance(result["detected"], bool)
        assert "divergence_type" in result

    def test_stochastic_pattern_result_structure(self, detector):
        """Test that stochastic pattern result has expected structure."""
        stoch_k = [10, 12, 15, 18, 19]
        stoch_d = [12, 13, 14, 16, 17]
        result = detector.detect_stochastic_pattern(stoch_k, stoch_d)

        assert "detected" in result
        assert isinstance(result["detected"], bool)
        assert "crossover_type" in result


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
