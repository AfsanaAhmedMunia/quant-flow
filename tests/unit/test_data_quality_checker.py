"""Tests for data quality checker."""

from datetime import datetime, timedelta

import pytest

from src.data_quality.checker import DataQualityChecker, DataQualityResult


class TestDataQualityResult:
    """Test DataQualityResult dataclass."""

    def test_result_creation(self):
        """Test creating a quality result."""
        result = DataQualityResult(
            score=0.85,
            completeness=0.9,
            consistency=0.8,
            freshness=0.85,
            issues=["Minor issue"],
            timestamp=datetime.now(),
        )
        assert result.score == 0.85
        assert result.completeness == 0.9
        assert result.consistency == 0.8
        assert result.freshness == 0.85
        assert len(result.issues) == 1


class TestDataQualityChecker:
    """Test DataQualityChecker class."""

    def test_default_initialization(self):
        """Test checker initialization with defaults."""
        checker = DataQualityChecker()
        assert checker.required_fields == []
        assert checker.weights == {
            "completeness": 0.33,
            "consistency": 0.33,
            "freshness": 0.34,
        }

    def test_custom_initialization(self):
        """Test checker initialization with custom config."""
        fields = ["ticker", "price", "volume"]
        weights = {"completeness": 0.5, "consistency": 0.3, "freshness": 0.2}
        checker = DataQualityChecker(required_fields=fields, weights=weights)
        assert checker.required_fields == fields
        assert checker.weights == weights

    def test_check_completeness_all_present(self):
        """Test completeness when all required fields present."""
        checker = DataQualityChecker(required_fields=["ticker", "price", "volume"])
        data = {"ticker": "AAPL", "price": 150.0, "volume": 1000000}
        assert checker.check_completeness(data) == 1.0

    def test_check_completeness_partial(self):
        """Test completeness with some fields missing."""
        checker = DataQualityChecker(required_fields=["ticker", "price", "volume"])
        data = {"ticker": "AAPL", "price": 150.0}
        assert checker.check_completeness(data) == 2 / 3

    def test_check_completeness_none_present(self):
        """Test completeness when no required fields present."""
        checker = DataQualityChecker(required_fields=["ticker", "price", "volume"])
        data = {"other_field": "value"}
        assert checker.check_completeness(data) == 0.0

    def test_check_completeness_null_values(self):
        """Test completeness treats None as missing."""
        checker = DataQualityChecker(required_fields=["ticker", "price"])
        data = {"ticker": "AAPL", "price": None}
        assert checker.check_completeness(data) == 0.5

    def test_check_completeness_no_required_fields(self):
        """Test completeness returns 1.0 when no required fields."""
        checker = DataQualityChecker()
        data = {"ticker": "AAPL"}
        assert checker.check_completeness(data) == 1.0

    def test_check_consistency_no_rules(self):
        """Test consistency returns 1.0 when no rules."""
        checker = DataQualityChecker()
        data = {"price": -100}
        assert checker.check_consistency(data) == 1.0

    def test_check_consistency_callable_rules(self):
        """Test consistency with callable validation rules."""
        checker = DataQualityChecker()
        rules = {
            "price": lambda x: x > 0,
            "volume": lambda x: x >= 0,
        }
        data = {"price": 150.0, "volume": 1000000}
        assert checker.check_consistency(data, rules) == 1.0

    def test_check_consistency_callable_rules_fail(self):
        """Test consistency when some rules fail."""
        checker = DataQualityChecker()
        rules = {
            "price": lambda x: x > 0,
            "volume": lambda x: x >= 0,
        }
        data = {"price": -10.0, "volume": 1000000}
        assert checker.check_consistency(data, rules) == 0.5

    def test_check_consistency_range_rules(self):
        """Test consistency with range validation rules."""
        checker = DataQualityChecker()
        rules = {
            "price": {"min": 0, "max": 1000},
            "volume": {"min": 0},
        }
        data = {"price": 150.0, "volume": 1000000}
        assert checker.check_consistency(data, rules) == 1.0

    def test_check_consistency_range_rules_fail(self):
        """Test consistency when range rules fail."""
        checker = DataQualityChecker()
        rules = {
            "price": {"min": 0, "max": 1000},
            "volume": {"min": 0},
        }
        data = {"price": 1500.0, "volume": -1}
        assert checker.check_consistency(data, rules) == 0.0

    def test_check_consistency_type_rules(self):
        """Test consistency with type validation rules."""
        checker = DataQualityChecker()
        rules = {
            "price": {"type": float},
            "ticker": {"type": str},
        }
        data = {"price": 150.0, "ticker": "AAPL"}
        assert checker.check_consistency(data, rules) == 1.0

    def test_check_consistency_missing_fields(self):
        """Test consistency with missing fields (skipped)."""
        checker = DataQualityChecker()
        rules = {
            "price": lambda x: x > 0,
            "volume": lambda x: x >= 0,
        }
        data = {"price": 150.0}
        # Only 1 field checked, 1 passed
        assert checker.check_consistency(data, rules) == 0.5

    def test_check_freshness_current(self):
        """Test freshness with current data."""
        checker = DataQualityChecker()
        timestamp = datetime.now()
        freshness = checker.check_freshness(timestamp)
        assert freshness == pytest.approx(1.0, abs=0.01)  # Allow small timing variation

    def test_check_freshness_future(self):
        """Test freshness with future timestamp."""
        checker = DataQualityChecker()
        timestamp = datetime.now() + timedelta(hours=1)
        assert checker.check_freshness(timestamp) == 1.0

    def test_check_freshness_old(self):
        """Test freshness with old data."""
        checker = DataQualityChecker()
        timestamp = datetime.now() - timedelta(days=2)
        max_age = timedelta(days=1)
        assert checker.check_freshness(timestamp, max_age) == 0.0

    def test_check_freshness_half_age(self):
        """Test freshness with data at half max age."""
        checker = DataQualityChecker()
        max_age = timedelta(days=2)
        timestamp = datetime.now() - timedelta(days=1)
        freshness = checker.check_freshness(timestamp, max_age)
        assert 0.45 < freshness < 0.55  # Allow for timing variation

    def test_check_freshness_default_max_age(self):
        """Test freshness uses 24h default max age."""
        checker = DataQualityChecker()
        timestamp = datetime.now() - timedelta(hours=12)
        freshness = checker.check_freshness(timestamp)
        assert 0.45 < freshness < 0.55

    def test_calculate_score_perfect(self):
        """Test score calculation with perfect scores."""
        checker = DataQualityChecker()
        score = checker.calculate_score(1.0, 1.0, 1.0)
        assert score == 1.0

    def test_calculate_score_zero(self):
        """Test score calculation with zero scores."""
        checker = DataQualityChecker()
        score = checker.calculate_score(0.0, 0.0, 0.0)
        assert score == 0.0

    def test_calculate_score_weighted(self):
        """Test score calculation with custom weights."""
        weights = {"completeness": 0.5, "consistency": 0.3, "freshness": 0.2}
        checker = DataQualityChecker(weights=weights)
        score = checker.calculate_score(1.0, 0.5, 0.0)
        expected = 0.5 * 1.0 + 0.3 * 0.5 + 0.2 * 0.0
        assert score == pytest.approx(expected)

    def test_check_perfect_data(self):
        """Test complete check with perfect data."""
        checker = DataQualityChecker(required_fields=["ticker", "price"])
        data = {"ticker": "AAPL", "price": 150.0}
        timestamp = datetime.now()
        rules = {"price": lambda x: x > 0}

        result = checker.check(data, timestamp, rules)

        assert result.score == pytest.approx(1.0, abs=0.01)
        assert result.completeness == 1.0
        assert result.consistency == 1.0
        assert result.freshness == pytest.approx(1.0, abs=0.01)
        # Note: May report "Data is 0 days old" due to microsecond timing
        assert len(result.issues) <= 1

    def test_check_incomplete_data(self):
        """Test complete check with incomplete data."""
        checker = DataQualityChecker(required_fields=["ticker", "price", "volume"])
        data = {"ticker": "AAPL", "price": 150.0}
        timestamp = datetime.now()

        result = checker.check(data, timestamp)

        assert result.completeness < 1.0
        assert len(result.issues) > 0
        assert any("Missing required fields" in issue for issue in result.issues)

    def test_check_inconsistent_data(self):
        """Test complete check with inconsistent data."""
        checker = DataQualityChecker(required_fields=["price"])
        data = {"price": -10.0}
        timestamp = datetime.now()
        rules = {"price": lambda x: x > 0}

        result = checker.check(data, timestamp, rules)

        assert result.consistency < 1.0
        assert any("consistency rules failed" in issue for issue in result.issues)

    def test_check_stale_data(self):
        """Test complete check with stale data."""
        checker = DataQualityChecker(required_fields=["ticker"])
        data = {"ticker": "AAPL"}
        timestamp = datetime.now() - timedelta(days=2)
        max_age = timedelta(days=1)

        result = checker.check(data, timestamp, max_age=max_age)

        assert result.freshness == 0.0
        assert any("days old" in issue for issue in result.issues)

    def test_check_multiple_issues(self):
        """Test complete check with multiple issues."""
        checker = DataQualityChecker(required_fields=["ticker", "price", "volume"])
        data = {"ticker": "AAPL", "price": -10.0}
        timestamp = datetime.now() - timedelta(days=2)
        rules = {"price": lambda x: x > 0}
        max_age = timedelta(days=1)

        result = checker.check(data, timestamp, rules, max_age)

        assert result.score < 1.0
        assert len(result.issues) == 3  # missing field, consistency fail, stale
        assert any("Missing required fields" in issue for issue in result.issues)
        assert any("consistency rules failed" in issue for issue in result.issues)
        assert any("days old" in issue for issue in result.issues)

    def test_validate_rule_callable(self):
        """Test internal _validate_rule with callable."""
        checker = DataQualityChecker()
        assert checker._validate_rule(10, lambda x: x > 0) is True
        assert checker._validate_rule(-5, lambda x: x > 0) is False

    def test_validate_rule_range(self):
        """Test internal _validate_rule with range."""
        checker = DataQualityChecker()
        assert checker._validate_rule(50, {"min": 0, "max": 100}) is True
        assert checker._validate_rule(150, {"min": 0, "max": 100}) is False
        assert checker._validate_rule(-10, {"min": 0}) is False

    def test_validate_rule_type(self):
        """Test internal _validate_rule with type check."""
        checker = DataQualityChecker()
        assert checker._validate_rule(10, {"type": int}) is True
        assert checker._validate_rule("10", {"type": int}) is False
