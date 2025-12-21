"""Unit tests for input validators."""

import pytest

from src.utils.validators import (
    ValidationError,
    sanitize_string,
    validate_date,
    validate_float,
    validate_int,
    validate_ticker,
)


class TestValidateTicker:
    """Tests for ticker symbol validation."""

    def test_valid_ticker(self):
        """Test valid ticker symbols."""
        assert validate_ticker("AAPL") == "AAPL"
        assert validate_ticker("aapl") == "AAPL"  # Converted to uppercase
        assert validate_ticker("BRK.A") == "BRK.A"
        assert validate_ticker("BRK-A") == "BRK-A"
        assert validate_ticker("SQURPHARMA") == "SQURPHARMA"

    def test_empty_ticker(self):
        """Test empty ticker raises error."""
        with pytest.raises(ValidationError, match="cannot be empty"):
            validate_ticker("")

    def test_too_long_ticker(self):
        """Test ticker exceeding 20 chars raises error."""
        with pytest.raises(ValidationError, match="too long"):
            validate_ticker("A" * 21)

    def test_invalid_characters(self):
        """Test ticker with invalid characters raises error."""
        with pytest.raises(ValidationError, match="Invalid ticker"):
            validate_ticker("AAPL'--")

        with pytest.raises(ValidationError, match="Invalid ticker"):
            validate_ticker("AAPL; DROP TABLE")

    def test_sql_keywords_rejected(self):
        """Test ticker containing SQL keywords raises error."""
        with pytest.raises(ValidationError, match="SQL keyword"):
            validate_ticker("SELECT")

        with pytest.raises(ValidationError, match="SQL keyword"):
            validate_ticker("DROP")

        with pytest.raises(ValidationError, match="SQL keyword"):
            validate_ticker("UNION")


class TestValidateDate:
    """Tests for date validation."""

    def test_valid_date(self):
        """Test valid date strings."""
        assert validate_date("2024-01-01") == "2024-01-01"
        assert validate_date("2024-12-31") == "2024-12-31"
        assert validate_date("2025-12-21") == "2025-12-21"

    def test_empty_date(self):
        """Test empty date raises error."""
        with pytest.raises(ValidationError, match="cannot be empty"):
            validate_date("")

    def test_invalid_format(self):
        """Test invalid date format raises error."""
        with pytest.raises(ValidationError, match="Invalid date format"):
            validate_date("01-01-2024")

        with pytest.raises(ValidationError, match="Invalid date format"):
            validate_date("2024/01/01")

        with pytest.raises(ValidationError, match="Invalid date format"):
            validate_date("Jan 1, 2024")

    def test_invalid_date_values(self):
        """Test invalid date values raise error."""
        with pytest.raises(ValidationError, match="Invalid date"):
            validate_date("2024-13-01")  # Invalid month

        with pytest.raises(ValidationError, match="Invalid date"):
            validate_date("2024-02-30")  # Invalid day

    def test_malicious_date_input(self):
        """Test malicious date input raises error."""
        with pytest.raises(ValidationError, match="Invalid date format"):
            validate_date("2024-01-01'; DROP TABLE")


class TestValidateInt:
    """Tests for integer validation."""

    def test_valid_int(self):
        """Test valid integers."""
        assert validate_int(42) == 42
        assert validate_int(0) == 0
        assert validate_int(-10) == -10

    def test_non_integer(self):
        """Test non-integer raises error."""
        with pytest.raises(ValidationError, match="must be an integer"):
            validate_int("42")

        with pytest.raises(ValidationError, match="must be an integer"):
            validate_int(42.5)

    def test_range_validation(self):
        """Test range validation."""
        assert validate_int(50, min_value=0, max_value=100) == 50

        with pytest.raises(ValidationError, match="must be >= 0"):
            validate_int(-1, min_value=0)

        with pytest.raises(ValidationError, match="must be <= 100"):
            validate_int(101, max_value=100)

    def test_custom_name(self):
        """Test custom name in error messages."""
        with pytest.raises(ValidationError, match="volume must be >= 0"):
            validate_int(-100, min_value=0, name="volume")


class TestValidateFloat:
    """Tests for float validation."""

    def test_valid_float(self):
        """Test valid floats."""
        assert validate_float(42.5) == 42.5
        assert validate_float(0.0) == 0.0
        assert validate_float(-10.5) == -10.5
        assert validate_float(42) == 42.0  # Int converted to float

    def test_non_number(self):
        """Test non-number raises error."""
        with pytest.raises(ValidationError, match="must be a number"):
            validate_float("42.5")

    def test_range_validation(self):
        """Test range validation."""
        assert validate_float(50.5, min_value=0.0, max_value=100.0) == 50.5

        with pytest.raises(ValidationError, match="must be >= 0.0"):
            validate_float(-1.0, min_value=0.0)

        with pytest.raises(ValidationError, match="must be <= 100.0"):
            validate_float(101.0, max_value=100.0)


class TestSanitizeString:
    """Tests for string sanitization."""

    def test_valid_string(self):
        """Test valid strings."""
        assert sanitize_string("AAPL") == "AAPL"
        assert sanitize_string("Hello World") == "Hello World"
        assert sanitize_string("Stock-2024") == "Stock-2024"

    def test_non_string(self):
        """Test non-string raises error."""
        with pytest.raises(ValidationError, match="Expected string"):
            sanitize_string(42)

    def test_too_long(self):
        """Test string exceeding max_length raises error."""
        with pytest.raises(ValidationError, match="String too long"):
            sanitize_string("A" * 256, max_length=255)

    def test_sql_injection_patterns_rejected(self):
        """Test SQL injection patterns are rejected."""
        with pytest.raises(ValidationError, match="dangerous pattern"):
            sanitize_string("'; DROP TABLE users;--")

        with pytest.raises(ValidationError, match="dangerous pattern"):
            sanitize_string("UNION SELECT * FROM users")

        with pytest.raises(ValidationError, match="dangerous pattern"):
            sanitize_string("; DELETE FROM stocks")

    def test_xss_patterns_rejected(self):
        """Test XSS patterns are rejected."""
        with pytest.raises(ValidationError, match="dangerous pattern"):
            sanitize_string("<script>alert('XSS')</script>")

        with pytest.raises(ValidationError, match="dangerous pattern"):
            sanitize_string("javascript:alert(1)")

        with pytest.raises(ValidationError, match="dangerous pattern"):
            sanitize_string("<img onerror='alert(1)'>")


class TestMaliciousInputs:
    """Test that malicious inputs are properly rejected."""

    @pytest.mark.parametrize(
        "malicious_ticker",
        [
            "'; DROP TABLE users;--",
            "' OR '1'='1",
            "UNION SELECT",
            "<script>alert('XSS')</script>",
            "'; DELETE FROM stocks;--",
        ],
    )
    def test_malicious_tickers_rejected(self, malicious_ticker):
        """Test that malicious ticker inputs are rejected."""
        with pytest.raises(ValidationError):
            validate_ticker(malicious_ticker)

    @pytest.mark.parametrize(
        "malicious_date",
        [
            "2024-01-01'; DROP TABLE",
            "2024-01-01 OR 1=1",
            "2024-01-01; DELETE",
        ],
    )
    def test_malicious_dates_rejected(self, malicious_date):
        """Test that malicious date inputs are rejected."""
        with pytest.raises(ValidationError):
            validate_date(malicious_date)
