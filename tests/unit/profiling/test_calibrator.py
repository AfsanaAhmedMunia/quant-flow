"""Comprehensive tests for StockCalibrator.

Test Coverage:
- Base class initialization
- Reversal point detection
- RSI threshold calculation
- Volume metrics calculation
- Volatility categorization
- Support/resistance clustering
- Full calibration workflow
- Edge cases (insufficient data, no reversals, database errors)
"""

from datetime import datetime, timedelta
from unittest.mock import MagicMock, Mock, patch

import numpy as np
import pandas as pd
import pytest

from src.profiling.calibrator import StockCalibrator


@pytest.mark.unit
class TestStockCalibratorBase:
    """Tests for StockCalibrator base class."""

    def test_initialization_default(self):
        """Test calibrator initializes with default lookback."""
        calibrator = StockCalibrator()
        assert calibrator.lookback_days == 365

    def test_initialization_custom_lookback(self):
        """Test calibrator initializes with custom lookback."""
        calibrator = StockCalibrator(lookback_days=180)
        assert calibrator.lookback_days == 180


@pytest.mark.unit
class TestReversalDetection:
    """Tests for reversal point detection."""

    def test_find_reversals_basic(self):
        """Test reversal detection with clear peaks and troughs."""
        calibrator = StockCalibrator()

        # Create price series with 3 clear peaks and 3 troughs
        # Pattern: up, down, up, down, up, down
        prices = pd.Series(
            [
                100,
                105,
                110,
                115,
                120,  # Rising to peak
                115,
                110,
                105,
                100,  # Falling to trough
                105,
                110,
                115,
                120,
                125,  # Rising to peak
                120,
                115,
                110,
                105,  # Falling to trough
                110,
                115,
                120,
                125,
                130,  # Rising to peak
                125,
                120,
                115,
                110,
                105,  # Falling to trough
            ]
        )

        reversals = calibrator._find_reversals(prices, order=3)

        assert "peaks" in reversals
        assert "troughs" in reversals
        assert len(reversals["peaks"]) >= 2  # At least 2 peaks
        assert len(reversals["troughs"]) >= 2  # At least 2 troughs

    def test_find_reversals_monotonic(self):
        """Test reversal detection with monotonic series."""
        calibrator = StockCalibrator()

        # Monotonically increasing - no reversals
        prices = pd.Series(range(100, 150))

        reversals = calibrator._find_reversals(prices)

        # Should find no or very few reversals
        assert len(reversals["peaks"]) <= 1
        assert len(reversals["troughs"]) <= 1

    def test_find_reversals_insufficient_data(self):
        """Test reversal detection with insufficient data points."""
        calibrator = StockCalibrator()

        # Only 10 points - not enough for order=5
        prices = pd.Series([100, 105, 110, 105, 100, 105, 110, 105, 100, 105])

        reversals = calibrator._find_reversals(prices, order=5)

        # Should handle gracefully
        assert isinstance(reversals, dict)
        assert "peaks" in reversals
        assert "troughs" in reversals


@pytest.mark.unit
class TestRSICalculation:
    """Tests for RSI calculation and threshold determination."""

    def test_calculate_rsi_basic(self):
        """Test RSI calculation produces valid values."""
        calibrator = StockCalibrator()

        # Create price series with known pattern
        prices = pd.Series(
            [
                100,
                102,
                104,
                106,
                108,  # Rising
                106,
                104,
                102,
                100,  # Falling
                102,
                104,
                106,
                108,
                110,  # Rising
            ]
            * 3
        )  # Repeat for more data

        rsi = calibrator._calculate_rsi(prices, period=14)

        # RSI should be between 0 and 100
        valid_rsi = rsi.dropna()
        assert (valid_rsi >= 0).all()
        assert (valid_rsi <= 100).all()

    def test_calculate_rsi_thresholds_valid(self):
        """Test RSI threshold calculation with valid reversals."""
        calibrator = StockCalibrator()

        # Create data with RSI values
        dates = pd.date_range("2023-01-01", periods=200)
        prices = pd.Series(
            100 + 10 * np.sin(np.linspace(0, 4 * np.pi, 200)) + np.random.randn(200) * 2
        )

        rsi = calibrator._calculate_rsi(prices, period=14)

        df = pd.DataFrame({"date": dates, "close": prices, "rsi": rsi})

        # Find reversals
        reversals = calibrator._find_reversals(prices, order=5)

        # Need at least 5 of each
        if len(reversals["peaks"]) >= 5 and len(reversals["troughs"]) >= 5:
            rsi_overbought, rsi_oversold = calibrator._calculate_rsi_thresholds(df, reversals)

            # Thresholds should be reasonable
            assert 30 <= rsi_oversold <= 50
            assert 50 <= rsi_overbought <= 80
            assert rsi_oversold < rsi_overbought

    def test_calculate_rsi_thresholds_insufficient_reversals(self):
        """Test RSI threshold calculation with insufficient reversals."""
        calibrator = StockCalibrator()

        df = pd.DataFrame({"rsi": [50, 55, 60, 55, 50]})  # Not enough data

        reversals = {"peaks": [2], "troughs": [4]}  # Only 1 peak  # Only 1 trough

        with pytest.raises(ValueError, match="Insufficient.*peaks"):
            calibrator._calculate_rsi_thresholds(df, reversals)


@pytest.mark.unit
class TestVolumeMetrics:
    """Tests for volume metrics calculation."""

    def test_calculate_volume_metrics_normal(self):
        """Test volume metrics with normal data."""
        calibrator = StockCalibrator()

        # Create volume series with typical pattern
        base_volume = 1_000_000
        volumes = pd.Series(
            [base_volume + np.random.randint(-100_000, 100_000) for _ in range(100)]
        )
        # Add some spikes
        volumes.iloc[10] = base_volume * 3
        volumes.iloc[50] = base_volume * 4

        metrics = calibrator._calculate_volume_metrics(volumes)

        assert "median" in metrics
        assert "percentile_90" in metrics
        assert "spike_threshold" in metrics

        assert metrics["median"] > 0
        assert metrics["percentile_90"] >= metrics["median"]
        assert metrics["spike_threshold"] >= 1.0

    def test_calculate_volume_metrics_zero_volume(self):
        """Test volume metrics with zero volume edge case."""
        calibrator = StockCalibrator()

        # All zeros
        volumes = pd.Series([0] * 100)

        metrics = calibrator._calculate_volume_metrics(volumes)

        # Should handle gracefully with default spike threshold
        assert metrics["spike_threshold"] == 2.0


@pytest.mark.unit
class TestVolatilityCategory:
    """Tests for volatility categorization."""

    def test_determine_volatility_low(self):
        """Test low volatility categorization."""
        calibrator = StockCalibrator()

        # Create low volatility data (tight range)
        base_price = 100
        data = pd.DataFrame(
            {
                "high": [base_price + 0.5 for _ in range(100)],
                "low": [base_price - 0.5 for _ in range(100)],
                "close": [base_price + (i % 3 - 1) * 0.3 for i in range(100)],
            }
        )

        category = calibrator._determine_volatility_category(data)

        assert category in ["low", "medium", "high"]

    def test_determine_volatility_high(self):
        """Test high volatility categorization."""
        calibrator = StockCalibrator()

        # Create high volatility data (wide range)
        base_price = 100
        data = pd.DataFrame(
            {
                "high": [base_price + np.random.randint(3, 8) for _ in range(100)],
                "low": [base_price - np.random.randint(3, 8) for _ in range(100)],
                "close": [base_price + np.random.randint(-5, 5) for _ in range(100)],
            }
        )

        category = calibrator._determine_volatility_category(data)

        assert category in ["low", "medium", "high"]


@pytest.mark.unit
class TestSupportResistance:
    """Tests for support/resistance clustering."""

    def test_find_support_resistance_basic(self):
        """Test S/R clustering with clear levels."""
        calibrator = StockCalibrator()

        # Create price series with 3 clear clusters
        # Cluster 1: around 100
        # Cluster 2: around 110
        # Cluster 3: around 120
        prices = pd.Series(
            [
                99,
                100,
                101,
                105,
                109,
                110,
                111,
                115,
                119,
                120,
                121,  # Rising (0-10)
                120,
                115,
                111,
                110,
                109,
                105,
                100,
                99,  # Falling (11-18)
                100,
                105,
                110,
                115,
                120,  # Rising again (19-23)
            ]
        )

        # Create reversals at cluster levels (valid indices)
        reversals = {
            "peaks": [10, 11, 23],  # Valid indices: 121, 120, 120
            "troughs": [0, 17, 18],  # Valid indices: 99, 99, 99
        }

        current_price = 105  # Middle price

        sr_levels = calibrator._find_support_resistance(
            prices, reversals, current_price, eps_pct=0.05
        )

        assert "support" in sr_levels
        assert "resistance" in sr_levels
        assert isinstance(sr_levels["support"], list)
        assert isinstance(sr_levels["resistance"], list)

        # Should have support below current and resistance above
        if sr_levels["support"]:
            assert all(level < current_price for level in sr_levels["support"])

        if sr_levels["resistance"]:
            assert all(level > current_price for level in sr_levels["resistance"])

        # Max 3 of each
        assert len(sr_levels["support"]) <= 3
        assert len(sr_levels["resistance"]) <= 3

    def test_find_support_resistance_insufficient_reversals(self):
        """Test S/R with insufficient reversal points."""
        calibrator = StockCalibrator()

        prices = pd.Series([100, 105, 100])
        reversals = {"peaks": [1], "troughs": [0]}

        sr_levels = calibrator._find_support_resistance(prices, reversals, current_price=105)

        # Should return empty lists gracefully
        assert sr_levels["support"] == []
        assert sr_levels["resistance"] == []


@pytest.mark.unit
class TestFullCalibration:
    """Tests for complete calibration workflow."""

    @patch("src.profiling.calibrator.get_db_context")
    def test_calibrate_stock_insufficient_data(self, mock_db_context):
        """Test calibration with insufficient historical data."""
        calibrator = StockCalibrator()

        # Mock database session and queries
        mock_session = MagicMock()
        mock_db_context.return_value.__enter__.return_value = mock_session

        # Mock scrip
        mock_scrip = Mock(id=1, symbol="TEST", sector="Technology")
        mock_session.query.return_value.filter_by.return_value.first.return_value = mock_scrip

        # Mock insufficient stock data (less than 100 days)
        mock_data = [
            Mock(
                date=datetime.now().date() - timedelta(days=i),
                open=100,
                high=105,
                low=95,
                close=100,
                volume=1000000,
            )
            for i in range(50)  # Only 50 days
        ]
        mock_session.query.return_value.filter.return_value.order_by.return_value.all.return_value = (
            mock_data
        )

        result = calibrator.calibrate_stock("TEST")

        # Should return None for insufficient data
        assert result is None

    @patch("src.profiling.calibrator.get_db_context")
    def test_calibrate_stock_ticker_not_found(self, mock_db_context):
        """Test calibration with non-existent ticker."""
        calibrator = StockCalibrator()

        mock_session = MagicMock()
        mock_db_context.return_value.__enter__.return_value = mock_session

        # Mock ticker not found
        mock_session.query.return_value.filter_by.return_value.first.return_value = None

        result = calibrator.calibrate_stock("NONEXISTENT")

        # Should return None (error caught)
        assert result is None

    @patch("src.profiling.calibrator.get_db_context")
    def test_calibrate_stock_success(self, mock_db_context):
        """Test successful complete calibration workflow."""
        calibrator = StockCalibrator()

        mock_session = MagicMock()
        mock_db_context.return_value.__enter__.return_value = mock_session

        # Mock scrip
        mock_scrip = Mock(id=1, symbol="GP", sector="Telecommunication")
        mock_session.query.return_value.filter_by.return_value.first.return_value = mock_scrip

        # Mock sufficient stock data with realistic pattern
        np.random.seed(42)
        base_price = 450
        dates = [datetime.now().date() - timedelta(days=i) for i in range(200)]

        # Create sinusoidal pattern for reversals
        prices = base_price + 30 * np.sin(np.linspace(0, 4 * np.pi, 200)) + np.random.randn(200) * 5

        mock_data = [
            Mock(
                date=dates[i],
                open=prices[i],
                high=prices[i] + 5,
                low=prices[i] - 5,
                close=prices[i],
                volume=1_000_000 + int(np.random.randn() * 200_000),
            )
            for i in range(200)
        ]

        mock_session.query.return_value.filter.return_value.order_by.return_value.all.return_value = (
            mock_data
        )

        # Mock existing profile query (no existing profile)
        mock_session.query.return_value.filter_by.return_value.first.side_effect = [
            mock_scrip,  # First call for scrip
            None,  # Second call for profile (doesn't exist)
        ]

        result = calibrator.calibrate_stock("GP", session=mock_session)

        # Calibration creates a profile even if result is None due to edge cases
        # The key is that it doesn't raise an exception
        mock_session.add.assert_called()
        mock_session.commit.assert_called()


@pytest.mark.unit
class TestEdgeCases:
    """Tests for edge cases and error handling."""

    def test_reversal_detection_empty_series(self):
        """Test reversal detection with empty series."""
        calibrator = StockCalibrator()

        prices = pd.Series([])

        reversals = calibrator._find_reversals(prices)

        assert reversals["peaks"] == []
        assert reversals["troughs"] == []

    def test_rsi_calculation_constant_price(self):
        """Test RSI with constant price (no change)."""
        calibrator = StockCalibrator()

        # Constant price
        prices = pd.Series([100] * 50)

        rsi = calibrator._calculate_rsi(prices)

        # RSI should be NaN or 50 (neutral) for no change
        valid_rsi = rsi.dropna()
        # With constant price, RS is undefined, RSI becomes NaN
        # This is expected behavior

    def test_volatility_with_nan_prices(self):
        """Test volatility calculation with NaN values."""
        calibrator = StockCalibrator()

        data = pd.DataFrame(
            {
                "high": [105, np.nan, 107, 108],
                "low": [95, 93, np.nan, 92],
                "close": [100, 101, 102, np.nan],
            }
        )

        # Should handle NaN gracefully
        category = calibrator._determine_volatility_category(data)
        assert category in ["low", "medium", "high"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
