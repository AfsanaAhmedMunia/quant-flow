"""Connection retry logic with exponential backoff."""

import logging
import time
from collections.abc import Callable
from functools import wraps
from typing import Any, TypeVar

logger = logging.getLogger(__name__)

F = TypeVar("F", bound=Callable[..., Any])


class ConnectionRetryError(Exception):
    """Raised when connection retry exhausts all attempts."""

    pass


def retry_with_backoff(
    max_attempts: int = 3,
    initial_delay: float = 1.0,
    backoff_factor: float = 2.0,
) -> Callable[[F], F]:
    """Decorator for retrying database operations with exponential backoff.

    Uses exponential backoff strategy:
    - Attempt 1: immediate
    - Attempt 2: wait initial_delay seconds
    - Attempt 3: wait initial_delay * backoff_factor seconds
    - etc.

    Args:
        max_attempts: Maximum number of retry attempts (default: 3)
        initial_delay: Initial delay in seconds between retries (default: 1.0)
        backoff_factor: Multiplier for exponential backoff (default: 2.0)

    Returns:
        Decorated function that retries on connection errors

    Example:
        @retry_with_backoff(max_attempts=3, initial_delay=1, backoff_factor=2)
        def get_user_by_id(user_id: int) -> User:
            return session.query(User).filter(User.id == user_id).first()
    """

    def decorator(func: F) -> F:
        @wraps(func)
        def wrapper(*args, **kwargs):
            """Execute function with retry logic."""
            last_exception = None
            delay = initial_delay

            for attempt in range(1, max_attempts + 1):
                try:
                    logger.debug(f"Attempt {attempt}/{max_attempts}: {func.__name__}")
                    return func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    if attempt < max_attempts:
                        logger.warning(
                            f"Attempt {attempt} failed for {func.__name__}: {e}. "
                            f"Retrying in {delay}s..."
                        )
                        time.sleep(delay)
                        delay *= backoff_factor
                    else:
                        logger.error(f"All {max_attempts} attempts failed for {func.__name__}")

            # All attempts exhausted
            raise ConnectionRetryError(
                f"Failed to execute {func.__name__} after {max_attempts} attempts. "
                f"Last error: {last_exception}"
            ) from last_exception

        return wrapper  # type: ignore

    return decorator


def retry_connection(func: F) -> F:
    """Decorator for retrying database connection with default settings.

    Equivalent to @retry_with_backoff(max_attempts=3, initial_delay=1, backoff_factor=2)
    - 3 attempts total
    - 1s delay between attempts 1-2
    - 2s delay between attempts 2-3
    - Total maximum wait time: 3 seconds

    Args:
        func: Function to decorate

    Returns:
        Decorated function with retry logic

    Example:
        @retry_connection
        def connect_to_database() -> Engine:
            return create_engine(DATABASE_URL)
    """
    return retry_with_backoff(max_attempts=3, initial_delay=1.0, backoff_factor=2.0)(func)
