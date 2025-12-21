"""Tests for data quality alert system."""

import logging
from datetime import datetime

import pytest

from src.data_quality.alerts import (
    AlertLevel,
    DataQualityAlert,
    DataQualityAlerter,
    DataQualityError,
)


class TestDataQualityAlert:
    """Tests for DataQualityAlert class."""

    def test_alert_creation(self):
        """Test creating a basic alert."""
        alert = DataQualityAlert(
            level=AlertLevel.WARNING,
            message="Test warning",
            score=0.65,
            issues=["missing_data"],
        )
        assert alert.level == AlertLevel.WARNING
        assert alert.message == "Test warning"
        assert alert.score == 0.65
        assert alert.issues == ["missing_data"]

    def test_alert_with_date_range(self):
        """Test alert with date range."""
        start = datetime(2024, 1, 1)
        end = datetime(2024, 1, 31)
        alert = DataQualityAlert(
            level=AlertLevel.INFO,
            message="Test",
            score=0.9,
            date_range_start=start,
            date_range_end=end,
        )
        assert alert.date_range_start == start
        assert alert.date_range_end == end

    def test_alert_string_representation(self):
        """Test alert string formatting."""
        alert = DataQualityAlert(
            level=AlertLevel.WARNING,
            message="Data issue",
            score=0.65,
            issues=["missing_data", "invalid_values"],
            component="completeness",
        )
        alert_str = str(alert)
        assert "[WARNING]" in alert_str
        assert "65.00%" in alert_str
        assert "completeness" in alert_str
        assert "missing_data" in alert_str

    def test_alert_string_with_date_range(self):
        """Test alert string with date range."""
        start = datetime(2024, 1, 1)
        end = datetime(2024, 1, 31)
        alert = DataQualityAlert(
            level=AlertLevel.ERROR,
            message="Critical issue",
            score=0.3,
            date_range_start=start,
            date_range_end=end,
        )
        alert_str = str(alert)
        assert "2024-01-01" in alert_str
        assert "2024-01-31" in alert_str


class TestDataQualityAlerter:
    """Tests for DataQualityAlerter class."""

    def test_alerter_creation(self):
        """Test creating an alerter."""
        alerter = DataQualityAlerter()
        assert alerter.warning_threshold == 0.7
        assert alerter.error_threshold == 0.5
        assert len(alerter.alerts) == 0

    def test_custom_thresholds(self):
        """Test alerter with custom thresholds."""
        alerter = DataQualityAlerter(warning_threshold=0.8, error_threshold=0.6)
        assert alerter.warning_threshold == 0.8
        assert alerter.error_threshold == 0.6

    def test_good_quality_no_alert(self):
        """Test that good quality doesn't raise alert."""
        alerter = DataQualityAlerter()
        alert = alerter.check_quality(0.95, [])
        assert alert is not None
        assert alert.level == AlertLevel.INFO
        assert len(alerter.alerts) == 1

    def test_warning_quality(self):
        """Test warning when quality is degraded."""
        alerter = DataQualityAlerter(warning_threshold=0.7, error_threshold=0.5)
        alert = alerter.check_quality(0.65, ["missing_data"])
        assert alert is not None
        assert alert.level == AlertLevel.WARNING
        assert alert.score == 0.65
        assert "missing_data" in alert.issues

    def test_error_quality_raises_exception(self):
        """Test that poor quality raises DataQualityError."""
        alerter = DataQualityAlerter(warning_threshold=0.7, error_threshold=0.5)
        with pytest.raises(DataQualityError):
            alerter.check_quality(0.4, ["invalid_ohlc", "missing_data"])

    def test_error_quality_stores_alert(self):
        """Test that error is logged before raising."""
        alerter = DataQualityAlerter(warning_threshold=0.7, error_threshold=0.5)
        with pytest.raises(DataQualityError):
            alerter.check_quality(0.3, ["invalid_ohlc"])
        assert len(alerter.alerts) == 1
        assert alerter.alerts[0].level == AlertLevel.ERROR

    def test_multiple_alerts(self):
        """Test storing multiple alerts."""
        alerter = DataQualityAlerter()
        alerter.check_quality(0.95, [])  # Good
        alerter.check_quality(0.65, ["issue1"])  # Warning
        assert len(alerter.alerts) == 2

    def test_get_alerts_by_level(self):
        """Test filtering alerts by level."""
        alerter = DataQualityAlerter(warning_threshold=0.7, error_threshold=0.5)
        alerter.check_quality(0.95, [])  # INFO
        alerter.check_quality(0.65, ["issue1"])  # WARNING
        with pytest.raises(DataQualityError):
            alerter.check_quality(0.3, ["issue2"])  # ERROR

        assert len(alerter.get_alerts(AlertLevel.INFO)) == 1
        assert len(alerter.get_alerts(AlertLevel.WARNING)) == 1
        assert len(alerter.get_alerts(AlertLevel.ERROR)) == 1

    def test_clear_alerts(self):
        """Test clearing all alerts."""
        alerter = DataQualityAlerter()
        alerter.check_quality(0.95, [])
        alerter.check_quality(0.65, ["issue"])
        assert len(alerter.alerts) == 2

        alerter.clear_alerts()
        assert len(alerter.alerts) == 0

    def test_alert_summary(self):
        """Test getting alert summary."""
        alerter = DataQualityAlerter(warning_threshold=0.7, error_threshold=0.5)
        alerter.check_quality(0.95, [])  # INFO
        alerter.check_quality(0.95, [])  # INFO
        alerter.check_quality(0.65, ["issue1"])  # WARNING
        with pytest.raises(DataQualityError):
            alerter.check_quality(0.3, ["issue2"])  # ERROR

        summary = alerter.get_alert_summary()
        assert summary["info"] == 2
        assert summary["warning"] == 1
        assert summary["error"] == 1

    def test_alert_with_component(self):
        """Test alert tracking component that failed."""
        alerter = DataQualityAlerter()
        alerter.check_quality(0.6, ["high_nulls"], component="completeness")  # WARNING
        alert = alerter.alerts[0]
        assert alert.component == "completeness"

    def test_alert_with_date_range(self):
        """Test alert with date range information."""
        alerter = DataQualityAlerter()
        start = datetime(2024, 1, 1)
        end = datetime(2024, 1, 31)
        alerter.check_quality(0.65, ["issue"], date_range_start=start, date_range_end=end)
        alert = alerter.alerts[0]
        assert alert.date_range_start == start
        assert alert.date_range_end == end

    def test_logging_integration(self, caplog):
        """Test that alerts are logged correctly."""
        alerter = DataQualityAlerter(warning_threshold=0.7, error_threshold=0.5)

        with caplog.at_level(logging.INFO):
            alerter.check_quality(0.95, [])  # INFO level
            assert "good" in caplog.text.lower()

        caplog.clear()

        with caplog.at_level(logging.WARNING):
            alerter.check_quality(0.65, ["issue"])  # WARNING level
            assert "degraded" in caplog.text.lower()

    def test_threshold_boundary_warning(self):
        """Test exact boundary conditions for warning."""
        alerter = DataQualityAlerter(warning_threshold=0.7, error_threshold=0.5)

        # Exactly at warning threshold - should be OK
        alert = alerter.check_quality(0.7, [])
        assert alert.level == AlertLevel.INFO

        # Just below warning threshold - should warn
        alert = alerter.check_quality(0.699, [])
        assert alert.level == AlertLevel.WARNING

    def test_threshold_boundary_error(self):
        """Test exact boundary conditions for error."""
        alerter = DataQualityAlerter(warning_threshold=0.7, error_threshold=0.5)

        # Exactly at error threshold - should warn
        alert = alerter.check_quality(0.5, ["issue"])
        assert alert.level == AlertLevel.WARNING

        # Just below error threshold - should error
        with pytest.raises(DataQualityError):
            alerter.check_quality(0.499, ["issue"])


class TestDataQualityErrorException:
    """Tests for DataQualityError exception."""

    def test_error_is_exception(self):
        """Test that DataQualityError is an Exception."""
        assert issubclass(DataQualityError, Exception)

    def test_raise_error_with_message(self):
        """Test raising error with custom message."""
        with pytest.raises(DataQualityError) as exc_info:
            raise DataQualityError("Custom error message")
        assert "Custom error message" in str(exc_info.value)

    def test_catch_error(self):
        """Test catching DataQualityError."""
        alerter = DataQualityAlerter(error_threshold=0.5)
        with pytest.raises(DataQualityError) as exc_info:
            alerter.check_quality(0.3, ["critical_issue"])
        assert "critical_issue" in str(exc_info.value)
