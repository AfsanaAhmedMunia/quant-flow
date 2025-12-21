"""Unit tests for database retry logic."""

import time

import pytest

from src.database.retry import ConnectionRetryError, retry_connection, retry_with_backoff


class TestRetryWithBackoff:
    """Test suite for retry_with_backoff decorator."""

    def test_success_on_first_attempt(self):
        """Test function succeeds on first attempt without retry."""
        call_count = 0

        @retry_with_backoff(max_attempts=3, initial_delay=0.1, backoff_factor=2.0)
        def successful_func():
            nonlocal call_count
            call_count += 1
            return "success"

        result = successful_func()

        assert result == "success"
        assert call_count == 1

    def test_success_on_second_attempt(self):
        """Test function succeeds on second attempt after one failure."""
        call_count = 0

        @retry_with_backoff(max_attempts=3, initial_delay=0.05, backoff_factor=2.0)
        def sometimes_fails():
            nonlocal call_count
            call_count += 1
            if call_count < 2:
                raise ConnectionError("Connection failed")
            return "success"

        result = sometimes_fails()

        assert result == "success"
        assert call_count == 2

    def test_success_on_third_attempt(self):
        """Test function succeeds on third attempt after two failures."""
        call_count = 0

        @retry_with_backoff(max_attempts=3, initial_delay=0.05, backoff_factor=2.0)
        def fails_twice():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise RuntimeError("Error")
            return "success"

        result = fails_twice()

        assert result == "success"
        assert call_count == 3

    def test_failure_after_max_attempts(self):
        """Test function raises ConnectionRetryError after max attempts exceeded."""
        call_count = 0

        @retry_with_backoff(max_attempts=3, initial_delay=0.05, backoff_factor=2.0)
        def always_fails():
            nonlocal call_count
            call_count += 1
            raise ValueError("Always fails")

        with pytest.raises(ConnectionRetryError) as exc_info:
            always_fails()

        assert call_count == 3
        assert "after 3 attempts" in str(exc_info.value)

    def test_exponential_backoff_timing(self):
        """Test that exponential backoff delays are applied correctly."""
        call_times = []

        @retry_with_backoff(max_attempts=3, initial_delay=0.1, backoff_factor=2.0)
        def timed_failure():
            call_times.append(time.time())
            raise ValueError("Fail")

        with pytest.raises(ConnectionRetryError):
            timed_failure()

        # Check that we have 3 attempts
        assert len(call_times) == 3

        # Check delays are approximately correct (with tolerance for timing)
        # Expected delays: 0s (first attempt), 0.1s, 0.2s
        delay_1 = call_times[1] - call_times[0]
        delay_2 = call_times[2] - call_times[1]

        # Allow 50ms tolerance for timing variations
        assert 0.05 < delay_1 < 0.15, f"First delay was {delay_1}s"
        assert 0.15 < delay_2 < 0.25, f"Second delay was {delay_2}s"

    def test_custom_max_attempts(self):
        """Test custom max_attempts parameter."""
        call_count = 0

        @retry_with_backoff(max_attempts=5, initial_delay=0.01, backoff_factor=1.0)
        def fails_always():
            nonlocal call_count
            call_count += 1
            raise RuntimeError("Fail")

        with pytest.raises(ConnectionRetryError):
            fails_always()

        assert call_count == 5

    def test_custom_initial_delay(self):
        """Test custom initial_delay parameter."""
        call_times = []

        @retry_with_backoff(max_attempts=2, initial_delay=0.2, backoff_factor=1.0)
        def fails_once():
            call_times.append(time.time())
            raise RuntimeError("Fail")

        with pytest.raises(ConnectionRetryError):
            fails_once()

        delay = call_times[1] - call_times[0]
        assert 0.15 < delay < 0.25

    def test_preserves_function_metadata(self):
        """Test that decorator preserves function name and docstring."""

        @retry_with_backoff()
        def documented_function():
            """Function with documentation."""
            return "result"

        assert documented_function.__name__ == "documented_function"
        assert "Function with documentation" in documented_function.__doc__

    def test_passes_arguments_correctly(self):
        """Test that decorator passes arguments and kwargs correctly."""

        @retry_with_backoff()
        def function_with_args(a, b, c=None):
            return f"{a}-{b}-{c}"

        result = function_with_args(1, 2, c=3)
        assert result == "1-2-3"

    def test_catches_all_exception_types(self):
        """Test that decorator catches and retries on any exception type."""
        call_count = 0

        @retry_with_backoff(max_attempts=2, initial_delay=0.01, backoff_factor=1.0)
        def raises_custom_error():
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                raise KeyError("Custom error")
            raise TypeError("Different error")

        with pytest.raises(ConnectionRetryError):
            raises_custom_error()

        assert call_count == 2

    def test_wraps_last_exception(self):
        """Test that ConnectionRetryError wraps the last exception."""
        original_error = ValueError("Original error")

        @retry_with_backoff(max_attempts=1, initial_delay=0.01, backoff_factor=1.0)
        def fails_immediately():
            raise original_error

        with pytest.raises(ConnectionRetryError) as exc_info:
            fails_immediately()

        assert exc_info.value.__cause__ is original_error

    def test_zero_backoff_factor(self):
        """Test behavior with zero backoff factor (no delay increase)."""
        call_times = []

        @retry_with_backoff(max_attempts=3, initial_delay=0.05, backoff_factor=0.0)
        def always_fails():
            call_times.append(time.time())
            raise RuntimeError("Fail")

        with pytest.raises(ConnectionRetryError):
            always_fails()

        # With backoff_factor=0, subsequent delays should be ~0
        if len(call_times) >= 2:
            delay_1 = call_times[1] - call_times[0]
            assert 0.04 < delay_1 < 0.1  # First delay is 0.05s


class TestRetryConnection:
    """Test suite for retry_connection decorator."""

    def test_default_settings(self):
        """Test retry_connection uses correct default settings."""
        call_count = 0

        @retry_connection
        def sometimes_fails():
            nonlocal call_count
            call_count += 1
            if call_count < 2:
                raise ConnectionError("Failed")
            return "success"

        result = sometimes_fails()

        assert result == "success"
        assert call_count == 2

    def test_three_attempts_max(self):
        """Test retry_connection makes 3 attempts maximum."""
        call_count = 0

        @retry_connection
        def always_fails():
            nonlocal call_count
            call_count += 1
            raise RuntimeError("Always fails")

        with pytest.raises(ConnectionRetryError):
            always_fails()

        assert call_count == 3

    def test_exponential_backoff_sequence(self):
        """Test retry_connection uses 1s, 2s, 4s backoff sequence."""
        call_times = []

        @retry_connection
        def fails_immediately():
            call_times.append(time.time())
            raise RuntimeError("Fail")

        with pytest.raises(ConnectionRetryError):
            fails_immediately()

        # Verify we have 3 attempts
        assert len(call_times) == 3

        # Verify delays: 1s then 2s (with tolerance)
        delay_1 = call_times[1] - call_times[0]
        delay_2 = call_times[2] - call_times[1]

        assert 0.9 < delay_1 < 1.1, f"First delay was {delay_1}s, expected ~1s"
        assert 1.9 < delay_2 < 2.1, f"Second delay was {delay_2}s, expected ~2s"

    def test_preserves_function_metadata_with_retry_connection(self):
        """Test that retry_connection preserves function properties."""

        @retry_connection
        def my_function():
            """My function docstring."""
            return "result"

        assert my_function.__name__ == "my_function"
        assert "My function docstring" in my_function.__doc__


class TestConnectionRetryError:
    """Test suite for ConnectionRetryError exception."""

    def test_is_exception_subclass(self):
        """Test that ConnectionRetryError is an Exception subclass."""
        error = ConnectionRetryError("Test message")
        assert isinstance(error, Exception)

    def test_error_message(self):
        """Test error message is preserved."""
        message = "Connection failed after retries"
        error = ConnectionRetryError(message)
        assert str(error) == message

    def test_can_be_caught_as_exception(self):
        """Test ConnectionRetryError can be caught as Exception."""

        @retry_with_backoff(max_attempts=1, initial_delay=0.01, backoff_factor=1.0)
        def fails():
            raise ValueError("Original")

        try:
            fails()
            raise AssertionError("Should have raised exception")
        except Exception as e:
            assert isinstance(e, ConnectionRetryError)


class TestRetryIntegration:
    """Integration tests for retry logic with real scenarios."""

    def test_network_error_recovery(self):
        """Test recovering from network-like errors."""
        attempt_count = [0]

        @retry_with_backoff(max_attempts=3, initial_delay=0.01, backoff_factor=1.0)
        def connect_with_transient_failure():
            attempt_count[0] += 1
            if attempt_count[0] < 3:
                raise ConnectionError("Network unreachable")
            return {"status": "connected"}

        result = connect_with_transient_failure()
        assert result["status"] == "connected"
        assert attempt_count[0] == 3

    def test_timeout_recovery(self):
        """Test recovering from timeout errors."""
        attempt_count = [0]

        @retry_connection
        def slow_operation():
            attempt_count[0] += 1
            if attempt_count[0] == 1:
                raise TimeoutError("Operation timed out")
            return "completed"

        result = slow_operation()
        assert result == "completed"

    def test_mixed_error_types(self):
        """Test retry logic with different error types."""
        attempt_count = [0]

        @retry_with_backoff(max_attempts=4, initial_delay=0.01, backoff_factor=1.0)
        def operation_with_mixed_errors():
            attempt_count[0] += 1
            if attempt_count[0] == 1:
                raise ConnectionError("Connection failed")
            elif attempt_count[0] == 2:
                raise TimeoutError("Timeout")
            elif attempt_count[0] == 3:
                raise RuntimeError("Runtime error")
            return "success"

        result = operation_with_mixed_errors()
        assert result == "success"
        assert attempt_count[0] == 4
