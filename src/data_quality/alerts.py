"""Data quality alert and error handling system."""

import logging
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

logger = logging.getLogger(__name__)


class AlertLevel(Enum):
    """Alert severity levels."""

    INFO = "info"
    WARNING = "warning"
    ERROR = "error"


class DataQualityError(Exception):
    """Raised when data quality score falls below critical threshold."""

    pass


class DataQualityWarning(UserWarning):
    """Warning for degraded data quality."""

    pass


@dataclass
class DataQualityAlert:
    """Represents a data quality alert."""

    level: AlertLevel
    message: str
    score: float
    issues: list[str] = field(default_factory=list)
    date_range_start: datetime | None = None
    date_range_end: datetime | None = None
    timestamp: datetime = field(default_factory=datetime.utcnow)
    component: str = ""  # e.g., "completeness", "consistency", "freshness"

    def __str__(self) -> str:
        """Format alert as string."""
        msg = f"[{self.level.value.upper()}] {self.message} (score: {self.score:.2%})"
        if self.component:
            msg += f" [{self.component}]"
        if self.issues:
            msg += f"\n  Issues: {', '.join(self.issues[:3])}"
            if len(self.issues) > 3:
                msg += f" (+ {len(self.issues) - 3} more)"
        if self.date_range_start and self.date_range_end:
            msg += (
                f"\n  Date range: {self.date_range_start.date()} "
                f"to {self.date_range_end.date()}"
            )
        return msg


class DataQualityAlerter:
    """Manages data quality alerts and logging."""

    def __init__(
        self,
        warning_threshold: float = 0.7,
        error_threshold: float = 0.5,
        enable_db_storage: bool = False,
    ):
        """Initialize alerter with thresholds.

        Args:
            warning_threshold: Score below this triggers warning (default 0.7)
            error_threshold: Score below this triggers error (default 0.5)
            enable_db_storage: Whether to store alerts in database
        """
        self.warning_threshold = warning_threshold
        self.error_threshold = error_threshold
        self.enable_db_storage = enable_db_storage
        self.alerts: list[DataQualityAlert] = []

    def check_quality(
        self,
        score: float,
        issues: list[str],
        component: str = "overall",
        date_range_start: datetime | None = None,
        date_range_end: datetime | None = None,
    ) -> DataQualityAlert | None:
        """Check quality score and create alert if needed.

        Args:
            score: Quality score (0-1)
            issues: List of quality issues found
            component: Component being checked (e.g., "completeness")
            date_range_start: Start of analyzed date range
            date_range_end: End of analyzed date range

        Returns:
            DataQualityAlert if one is generated, None otherwise

        Raises:
            DataQualityError: If score < error_threshold
        """
        alert = None

        if score < self.error_threshold:
            # Critical error
            alert = DataQualityAlert(
                level=AlertLevel.ERROR,
                message=(
                    f"Critical data quality issue: score {score:.2%} "
                    f"below error threshold {self.error_threshold:.2%}"
                ),
                score=score,
                issues=issues,
                component=component,
                date_range_start=date_range_start,
                date_range_end=date_range_end,
            )
            logger.error(str(alert))
            self.alerts.append(alert)
            raise DataQualityError(str(alert))

        elif score < self.warning_threshold:
            # Warning
            alert = DataQualityAlert(
                level=AlertLevel.WARNING,
                message=(
                    f"Data quality degraded: score {score:.2%} "
                    f"below warning threshold {self.warning_threshold:.2%}"
                ),
                score=score,
                issues=issues,
                component=component,
                date_range_start=date_range_start,
                date_range_end=date_range_end,
            )
            logger.warning(str(alert))
            self.alerts.append(alert)

        else:
            # All good
            alert = DataQualityAlert(
                level=AlertLevel.INFO,
                message=f"Data quality good: score {score:.2%}",
                score=score,
                issues=issues,
                component=component,
                date_range_start=date_range_start,
                date_range_end=date_range_end,
            )
            logger.info(str(alert))
            self.alerts.append(alert)

        return alert

    def get_alerts(self, level: AlertLevel | None = None) -> list[DataQualityAlert]:
        """Get alerts, optionally filtered by level.

        Args:
            level: Optional AlertLevel to filter by

        Returns:
            List of alerts, filtered if level specified
        """
        if level is None:
            return self.alerts
        return [a for a in self.alerts if a.level == level]

    def clear_alerts(self) -> None:
        """Clear all stored alerts."""
        self.alerts.clear()

    def get_alert_summary(self) -> dict[str, int]:
        """Get count of alerts by level.

        Returns:
            Dict with counts: {"info": N, "warning": N, "error": N}
        """
        return {
            "info": len(self.get_alerts(AlertLevel.INFO)),
            "warning": len(self.get_alerts(AlertLevel.WARNING)),
            "error": len(self.get_alerts(AlertLevel.ERROR)),
        }
