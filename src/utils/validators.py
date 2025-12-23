"""Input validators for database parameters to prevent SQL injection."""

import re
from datetime import datetime


class ValidationError(Exception):
    """Raised when input validation fails."""

    pass


def validate_ticker(symbol: str) -> str:
    """Validate stock ticker symbol.

    Args:
        symbol: Ticker symbol to validate

    Returns:
        Validated ticker symbol (uppercase)

    Raises:
        ValidationError: If ticker is invalid

    Rules:
        - 1-20 characters
        - Alphanumeric plus dash and dot
        - No SQL keywords or special characters
    """
    if not symbol:
        raise ValidationError("Ticker symbol cannot be empty")

    if len(symbol) > 20:
        raise ValidationError(f"Ticker symbol too long: {len(symbol)} chars (max 20)")

    # Allow alphanumeric, dash, dot, parentheses, ampersand (DSE tickers like "AMCL(PRAN)", "KAY&QUE")
    if not re.match(r"^[A-Za-z0-9\-\.\(\)&]+$", symbol):
        raise ValidationError(f"Invalid ticker symbol format: {symbol}")

    # Reject exact SQL keyword matches (not substrings, since "ORION" contains "OR")
    sql_keywords = {
        "SELECT",
        "INSERT",
        "UPDATE",
        "DELETE",
        "DROP",
        "CREATE",
        "ALTER",
        "UNION",
        "WHERE",
        "FROM",
        "EXEC",
        "EXECUTE",
        "SCRIPT",
        "JAVASCRIPT",
    }
    symbol_upper = symbol.upper()
    if symbol_upper in sql_keywords:
        raise ValidationError(f"Ticker is a SQL keyword: {symbol_upper}")

    return symbol.upper()


def validate_date(date_str: str) -> str:
    """Validate date string in ISO format (YYYY-MM-DD).

    Args:
        date_str: Date string to validate

    Returns:
        Validated date string

    Raises:
        ValidationError: If date is invalid
    """
    if not date_str:
        raise ValidationError("Date cannot be empty")

    # Check format
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", date_str):
        raise ValidationError(f"Invalid date format: {date_str} (expected YYYY-MM-DD)")

    # Validate actual date
    try:
        datetime.strptime(date_str, "%Y-%m-%d")
    except ValueError as e:
        raise ValidationError(f"Invalid date: {date_str} ({str(e)})") from None

    return date_str


def validate_int(
    value: int,
    min_value: int | None = None,
    max_value: int | None = None,
    name: str = "value",
) -> int:
    """Validate integer with optional range checking.

    Args:
        value: Integer value to validate
        min_value: Minimum allowed value (inclusive)
        max_value: Maximum allowed value (inclusive)
        name: Name of the value for error messages

    Returns:
        Validated integer

    Raises:
        ValidationError: If integer is invalid or out of range
    """
    if not isinstance(value, int):
        raise ValidationError(f"{name} must be an integer, got {type(value).__name__}")

    if min_value is not None and value < min_value:
        raise ValidationError(f"{name} must be >= {min_value}, got {value}")

    if max_value is not None and value > max_value:
        raise ValidationError(f"{name} must be <= {max_value}, got {value}")

    return value


def validate_float(
    value: float,
    min_value: float | None = None,
    max_value: float | None = None,
    name: str = "value",
) -> float:
    """Validate float with optional range checking.

    Args:
        value: Float value to validate
        min_value: Minimum allowed value (inclusive)
        max_value: Maximum allowed value (inclusive)
        name: Name of the value for error messages

    Returns:
        Validated float

    Raises:
        ValidationError: If float is invalid or out of range
    """
    if not isinstance(value, int | float):
        raise ValidationError(f"{name} must be a number, got {type(value).__name__}")

    value = float(value)

    if min_value is not None and value < min_value:
        raise ValidationError(f"{name} must be >= {min_value}, got {value}")

    if max_value is not None and value > max_value:
        raise ValidationError(f"{name} must be <= {max_value}, got {value}")

    return value


def sanitize_string(value: str, max_length: int = 255) -> str:
    """Sanitize string input by removing dangerous characters.

    Args:
        value: String to sanitize
        max_length: Maximum allowed length

    Returns:
        Sanitized string

    Raises:
        ValidationError: If string is too long or contains dangerous patterns
    """
    if not isinstance(value, str):
        raise ValidationError(f"Expected string, got {type(value).__name__}")

    if len(value) > max_length:
        raise ValidationError(f"String too long: {len(value)} chars (max {max_length})")

    # Reject strings with SQL injection patterns
    dangerous_patterns = [
        r"[';]--",  # SQL comments
        r";\s*DROP",  # Stacked queries
        r";\s*DELETE",
        r";\s*UPDATE",
        r"UNION\s+SELECT",  # Union injection
        r"<script",  # XSS
        r"javascript:",
        r"onerror=",
        r"onload=",
    ]

    value_upper = value.upper()
    for pattern in dangerous_patterns:
        if re.search(pattern, value_upper, re.IGNORECASE):
            raise ValidationError(f"Input contains dangerous pattern: {pattern}")

    return value
