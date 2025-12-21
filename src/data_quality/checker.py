"""Data quality checker for monitoring data integrity and completeness.

This module provides a framework for calculating data quality scores based on:
- Completeness: percentage of required fields with values
- Consistency: data follows expected patterns and ranges
- Freshness: data recency relative to expected update frequency
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any


@dataclass
class DataQualityResult:
    """Result of data quality assessment.

    Attributes:
        score: Overall quality score (0.0 to 1.0, higher is better)
        completeness: Completeness score (0.0 to 1.0)
        consistency: Consistency score (0.0 to 1.0)
        freshness: Freshness score (0.0 to 1.0)
        issues: List of quality issues found
        timestamp: When the check was performed
    """

    score: float
    completeness: float
    consistency: float
    freshness: float
    issues: list[str]
    timestamp: datetime


class DataQualityChecker:
    """Base class for data quality monitoring.

    Provides methods to check data completeness, consistency, and freshness,
    then calculates an overall quality score.
    """

    def __init__(
        self,
        required_fields: list[str] | None = None,
        weights: dict[str, float] | None = None,
    ):
        """Initialize checker with configuration.

        Args:
            required_fields: List of field names that must have values
            weights: Weights for score components (completeness, consistency, freshness)
                    Default: equal weights (0.33 each)
        """
        self.required_fields = required_fields or []
        self.weights = weights or {
            "completeness": 0.33,
            "consistency": 0.33,
            "freshness": 0.34,
        }

    def check_completeness(self, data: dict[str, Any]) -> float:
        """Check data completeness.

        Args:
            data: Dictionary of field name to value

        Returns:
            Completeness score (0.0 to 1.0)
            - 1.0: all required fields present and non-null
            - 0.0: no required fields present
        """
        if not self.required_fields:
            return 1.0

        present_count = sum(
            1 for field in self.required_fields if field in data and data[field] is not None
        )
        return present_count / len(self.required_fields)

    def check_consistency(self, data: dict[str, Any], rules: dict[str, Any] | None = None) -> float:
        """Check data consistency against rules.

        Args:
            data: Dictionary of field name to value
            rules: Optional validation rules per field

        Returns:
            Consistency score (0.0 to 1.0)
            - 1.0: all rules pass
            - 0.0: all rules fail
        """
        if not rules:
            return 1.0

        passed_count = 0
        total_count = len(rules)

        for field, rule in rules.items():
            if field not in data:
                continue

            value = data[field]
            if self._validate_rule(value, rule):
                passed_count += 1

        return passed_count / total_count if total_count > 0 else 1.0

    def check_freshness(
        self,
        timestamp: datetime,
        max_age: timedelta | None = None,
    ) -> float:
        """Check data freshness.

        Args:
            timestamp: When data was last updated
            max_age: Maximum acceptable age (default: 24 hours)

        Returns:
            Freshness score (0.0 to 1.0)
            - 1.0: data is current (age = 0)
            - 0.0: data exceeds max_age
        """
        if max_age is None:
            max_age = timedelta(days=1)

        now = datetime.now()
        age = now - timestamp

        if age <= timedelta(0):
            return 1.0

        if age >= max_age:
            return 0.0

        # Linear decay from 1.0 to 0.0 over max_age
        return 1.0 - (age.total_seconds() / max_age.total_seconds())

    def calculate_score(
        self,
        completeness: float,
        consistency: float,
        freshness: float,
    ) -> float:
        """Calculate weighted overall quality score.

        Args:
            completeness: Completeness score (0.0 to 1.0)
            consistency: Consistency score (0.0 to 1.0)
            freshness: Freshness score (0.0 to 1.0)

        Returns:
            Overall quality score (0.0 to 1.0)
        """
        return (
            self.weights["completeness"] * completeness
            + self.weights["consistency"] * consistency
            + self.weights["freshness"] * freshness
        )

    def check(
        self,
        data: dict[str, Any],
        timestamp: datetime,
        consistency_rules: dict[str, Any] | None = None,
        max_age: timedelta | None = None,
    ) -> DataQualityResult:
        """Perform complete data quality check.

        Args:
            data: Dictionary of field name to value
            timestamp: When data was last updated
            consistency_rules: Optional validation rules per field
            max_age: Maximum acceptable data age

        Returns:
            DataQualityResult with scores and issues
        """
        issues: list[str] = []

        # Check completeness
        completeness = self.check_completeness(data)
        if completeness < 1.0:
            missing_fields = [f for f in self.required_fields if f not in data or data[f] is None]
            issues.append(f"Missing required fields: {', '.join(missing_fields)}")

        # Check consistency
        consistency = self.check_consistency(data, consistency_rules)
        if consistency < 1.0:
            issues.append("Some consistency rules failed")

        # Check freshness
        freshness = self.check_freshness(timestamp, max_age)
        if freshness < 1.0:
            age = datetime.now() - timestamp
            issues.append(f"Data is {age.days} days old")

        # Calculate overall score
        score = self.calculate_score(completeness, consistency, freshness)

        return DataQualityResult(
            score=score,
            completeness=completeness,
            consistency=consistency,
            freshness=freshness,
            issues=issues,
            timestamp=datetime.now(),
        )

    def _validate_rule(self, value: Any, rule: Any) -> bool:
        """Validate value against a rule.

        Args:
            value: Value to validate
            rule: Validation rule (can be callable, range, etc.)

        Returns:
            True if value passes rule
        """
        if callable(rule):
            result = rule(value)
            return bool(result)

        if isinstance(rule, dict):
            # Range validation
            if "min" in rule and value < rule["min"]:
                return False
            if "max" in rule and value > rule["max"]:
                return False
            # Type validation
            if "type" in rule and not isinstance(value, rule["type"]):
                return False

        return True
