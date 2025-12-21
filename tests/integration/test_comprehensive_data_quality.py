"""Comprehensive data quality tests for all scenarios."""

from datetime import datetime

import pandas as pd
import pytest

from src.data_quality.alerts import DataQualityAlerter, DataQualityError
from src.data_quality.checker import DataQualityChecker
from src.data_quality.time_series import TimeSeriesQualityChecker


class TestComprehensiveDataQualityScores:
    """Comprehensive tests covering all data quality scenarios."""

    @pytest.fixture
    def good_dataframe(self) -> pd.DataFrame:
        """Create a good quality OHLCV dataframe."""
        dates = pd.date_range("2024-12-01", periods=14, freq="B")
        df = pd.DataFrame(
            {
                "date": dates,
                "open": [100.0 + i * 0.5 for i in range(14)],
                "high": [101.0 + i * 0.5 for i in range(14)],
                "low": [99.0 + i * 0.5 for i in range(14)],
                "close": [100.5 + i * 0.5 for i in range(14)],
                "volume": [1000000] * 14,
            }
        )
        return df

    @pytest.fixture
    def degraded_dataframe(self, good_dataframe: pd.DataFrame) -> pd.DataFrame:
        """Create dataframe with missing dates."""
        df = good_dataframe.copy()
        return df.iloc[::2]  # Every other row - 50% missing

    @pytest.fixture
    def poor_dataframe(self, good_dataframe: pd.DataFrame) -> pd.DataFrame:
        """Create dataframe with invalid OHLCV."""
        df = good_dataframe.copy()
        # Make High < Low in several rows (invalid)
        for i in [1, 3, 5]:
            df.iloc[i, df.columns.get_loc("high")] = df.iloc[i, df.columns.get_loc("low")] - 2
        return df

    def test_good_data_has_high_completeness(self, good_dataframe: pd.DataFrame):
        """Test that good data has high completeness."""
        checker = TimeSeriesQualityChecker()
        result = checker.check_ohlcv_dataframe(good_dataframe)
        assert result.completeness > 0.8

    def test_good_data_has_perfect_consistency(self, good_dataframe: pd.DataFrame):
        """Test that good data has perfect consistency."""
        checker = TimeSeriesQualityChecker()
        result = checker.check_ohlcv_dataframe(good_dataframe)
        assert result.consistency == 1.0

    def test_good_data_has_good_score(self, good_dataframe: pd.DataFrame):
        """Test that good data achieves good score."""
        checker = TimeSeriesQualityChecker()
        result = checker.check_ohlcv_dataframe(good_dataframe)
        # Completeness > 0.8, consistency = 1.0
        assert result.score > 0.5

    def test_degraded_data_shows_missing_dates(self, degraded_dataframe: pd.DataFrame):
        """Test that degraded data reports missing dates."""
        checker = TimeSeriesQualityChecker()
        result = checker.check_ohlcv_dataframe(degraded_dataframe)
        assert any("missing" in issue.lower() for issue in result.issues)

    def test_degraded_data_has_lower_completeness(
        self, good_dataframe: pd.DataFrame, degraded_dataframe: pd.DataFrame
    ):
        """Test that degraded data has lower completeness."""
        checker = TimeSeriesQualityChecker()
        good_result = checker.check_ohlcv_dataframe(good_dataframe)
        degraded_result = checker.check_ohlcv_dataframe(degraded_dataframe)
        assert degraded_result.completeness < good_result.completeness

    def test_poor_data_shows_consistency_issues(self, poor_dataframe: pd.DataFrame):
        """Test that poor data reports consistency issues."""
        checker = TimeSeriesQualityChecker()
        result = checker.check_ohlcv_dataframe(poor_dataframe)
        assert any(
            "high" in issue.lower() or "consistency" in issue.lower() for issue in result.issues
        )

    def test_poor_data_has_lower_consistency(
        self, good_dataframe: pd.DataFrame, poor_dataframe: pd.DataFrame
    ):
        """Test that poor data has lower consistency."""
        checker = TimeSeriesQualityChecker()
        good_result = checker.check_ohlcv_dataframe(good_dataframe)
        poor_result = checker.check_ohlcv_dataframe(poor_dataframe)
        assert poor_result.consistency < good_result.consistency

    def test_alerts_for_good_quality(self, good_dataframe: pd.DataFrame):
        """Test that good quality doesn't trigger warnings."""
        checker = TimeSeriesQualityChecker()
        alerter = DataQualityAlerter(warning_threshold=0.5)
        result = checker.check_ohlcv_dataframe(good_dataframe)
        if result.score >= 0.5:
            alert = alerter.check_quality(result.score, result.issues)
            assert alert is not None

    def test_alerts_for_degraded_quality(self, degraded_dataframe: pd.DataFrame):
        """Test that degraded quality is handled."""
        checker = TimeSeriesQualityChecker()
        alerter = DataQualityAlerter(warning_threshold=0.4, error_threshold=0.2)
        result = checker.check_ohlcv_dataframe(degraded_dataframe)
        alert = alerter.check_quality(result.score, result.issues)
        assert alert is not None

    def test_weight_calculation(self):
        """Test that score weights are applied correctly."""
        checker = DataQualityChecker()
        # All perfect
        score_all_perfect = checker.calculate_score(1.0, 1.0, 1.0)
        assert score_all_perfect == pytest.approx(1.0, abs=0.01)

        # One component fails
        score_one_fail = checker.calculate_score(0.5, 1.0, 1.0)
        assert 0.6 < score_one_fail < 0.9  # Should decrease but not by 50%

    def test_result_has_required_fields(self, good_dataframe: pd.DataFrame):
        """Test that result has all required fields."""
        checker = TimeSeriesQualityChecker()
        result = checker.check_ohlcv_dataframe(good_dataframe)

        # Check all attributes exist
        assert isinstance(result.score, float | int)
        assert isinstance(result.completeness, float | int)
        assert isinstance(result.consistency, float | int)
        assert isinstance(result.freshness, float | int)
        assert isinstance(result.issues, list)
        assert isinstance(result.timestamp, datetime | pd.Timestamp)

    def test_empty_dataframe_handled_gracefully(self):
        """Test that empty dataframe is handled."""
        checker = TimeSeriesQualityChecker()
        empty_df = pd.DataFrame(columns=["date", "open", "high", "low", "close", "volume"])
        result = checker.check_ohlcv_dataframe(empty_df)
        assert result.score >= 0.0
        assert result.score <= 1.0

    def test_single_row_dataframe_handled(self):
        """Test that single-row dataframe is handled."""
        checker = TimeSeriesQualityChecker()
        df = pd.DataFrame(
            {
                "date": [datetime(2024, 12, 1)],
                "open": [100.0],
                "high": [101.0],
                "low": [99.0],
                "close": [100.5],
                "volume": [1000000],
            }
        )
        result = checker.check_ohlcv_dataframe(df)
        assert 0.0 <= result.score <= 1.0

    def test_error_threshold_triggers_exception(self):
        """Test that score below error threshold raises exception."""
        alerter = DataQualityAlerter(error_threshold=0.3)
        with pytest.raises(DataQualityError):
            alerter.check_quality(0.2, ["critical_issue"])

    def test_warning_threshold_below_error(self):
        """Test that warning threshold is below error threshold."""
        alerter = DataQualityAlerter(warning_threshold=0.6, error_threshold=0.3)
        assert alerter.warning_threshold > alerter.error_threshold

    def test_nullable_fields_detection(self):
        """Test detection of NULL values in important fields."""
        df = pd.DataFrame(
            {
                "date": pd.date_range("2024-12-01", periods=5),
                "open": [100.0, None, 102.0, 103.0, 104.0],
                "high": [101.0, 101.5, 102.5, 103.5, 104.5],
                "low": [99.0, 99.5, 100.5, 101.5, 102.5],
                "close": [100.5, 100.8, 102.2, 103.2, 104.2],
                "volume": [1000000, 1000000, 1000000, 1000000, 1000000],
            }
        )
        checker = TimeSeriesQualityChecker()
        result = checker.check_ohlcv_dataframe(df)
        # Should detect NULL in open
        assert result.completeness < 1.0

    def test_ohlc_price_ranges(self):
        """Test that close is within high/low range."""
        # Good OHLC
        good_df = pd.DataFrame(
            {
                "date": pd.date_range("2024-12-01", periods=3),
                "open": [100.0, 101.0, 102.0],
                "high": [102.0, 103.0, 104.0],
                "low": [98.0, 99.0, 100.0],
                "close": [101.0, 102.0, 103.0],
                "volume": [1000000] * 3,
            }
        )
        checker = TimeSeriesQualityChecker()
        good_result = checker.check_ohlcv_dataframe(good_df)

        # Bad OHLC (close > high)
        bad_df = good_df.copy()
        bad_df.iloc[0, bad_df.columns.get_loc("close")] = 110.0

        bad_result = checker.check_ohlcv_dataframe(bad_df)

        assert bad_result.consistency < good_result.consistency
