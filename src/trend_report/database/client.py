"""Database client with parameterized query support for SQL injection prevention."""

import os
from contextlib import contextmanager
from typing import Any

import psycopg2
from psycopg2.extras import RealDictCursor


class DatabaseClient:
    """Database client with secure parameterized queries.

    All queries use psycopg2 %s placeholders to prevent SQL injection.
    """

    def __init__(
        self,
        host: str | None = None,
        port: int | None = None,
        database: str | None = None,
        user: str | None = None,
        password: str | None = None,
    ):
        """Initialize database client with connection parameters.

        Args:
            host: Database host (defaults to DB_HOST env var)
            port: Database port (defaults to DB_PORT env var)
            database: Database name (defaults to DB_NAME env var)
            user: Database user (defaults to DB_USER env var)
            password: Database password (defaults to DB_PASSWORD env var)
        """
        self.host = host or os.getenv("DB_HOST", "localhost")
        self.port = port or int(os.getenv("DB_PORT", "5432"))
        self.database = database or os.getenv("DB_NAME", "quant_flow")
        self.user = user or os.getenv("DB_USER", "postgres")
        self.password = password or os.getenv("DB_PASSWORD", "")
        self._connection: Any = None

    def connect(self) -> None:
        """Establish database connection."""
        if self._connection is None or self._connection.closed:
            self._connection = psycopg2.connect(
                host=self.host,
                port=self.port,
                database=self.database,
                user=self.user,
                password=self.password,
                cursor_factory=RealDictCursor,
            )

    def disconnect(self) -> None:
        """Close database connection."""
        if self._connection is not None and not self._connection.closed:
            self._connection.close()
            self._connection = None

    @contextmanager
    def cursor(self):
        """Context manager for database cursor.

        Usage:
            with client.cursor() as cur:
                cur.execute("SELECT * FROM stocks WHERE symbol = %s", (symbol,))
        """
        self.connect()
        if self._connection is None:
            raise RuntimeError("Failed to establish database connection")
        cur = self._connection.cursor()
        try:
            yield cur
            self._connection.commit()
        except Exception:
            self._connection.rollback()
            raise
        finally:
            cur.close()

    def execute_query(
        self, query: str, params: tuple[Any, ...] | None = None
    ) -> list[dict[str, Any]]:
        """Execute a SELECT query with parameterized inputs.

        Args:
            query: SQL query with %s placeholders
            params: Tuple of parameters to bind to query

        Returns:
            List of result rows as dictionaries

        Example:
            results = client.execute_query(
                "SELECT * FROM stocks WHERE symbol = %s",
                (symbol,)
            )
        """
        with self.cursor() as cur:
            cur.execute(query, params or ())
            result = cur.fetchall()
            return list(result)

    def execute_insert(self, query: str, params: tuple[Any, ...] | None = None) -> None:
        """Execute an INSERT/UPDATE/DELETE query with parameterized inputs.

        Args:
            query: SQL query with %s placeholders
            params: Tuple of parameters to bind to query

        Example:
            client.execute_insert(
                "INSERT INTO stocks (symbol, date, close) VALUES (%s, %s, %s)",
                (symbol, date, close)
            )
        """
        with self.cursor() as cur:
            cur.execute(query, params or ())

    def fetch_stock_by_symbol(self, symbol: str) -> list[dict[str, Any]]:
        """Fetch stock data by symbol (parameterized query example).

        Args:
            symbol: Stock ticker symbol

        Returns:
            List of stock data rows
        """
        query = "SELECT * FROM stocks WHERE symbol = %s ORDER BY date DESC"
        return self.execute_query(query, (symbol,))

    def fetch_stock_data_range(
        self, symbol: str, start_date: str, end_date: str
    ) -> list[dict[str, Any]]:
        """Fetch stock data for a symbol within date range.

        Args:
            symbol: Stock ticker symbol
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)

        Returns:
            List of stock data rows
        """
        query = """
            SELECT * FROM stocks
            WHERE symbol = %s
            AND date >= %s
            AND date <= %s
            ORDER BY date ASC
        """
        return self.execute_query(query, (symbol, start_date, end_date))

    def insert_stock_data(
        self,
        symbol: str,
        date: str,
        open_price: float,
        high: float,
        low: float,
        close: float,
        volume: int,
    ) -> None:
        """Insert stock data with parameterized query.

        Args:
            symbol: Stock ticker symbol
            date: Trading date (YYYY-MM-DD)
            open_price: Opening price
            high: Highest price
            low: Lowest price
            close: Closing price
            volume: Trading volume
        """
        query = """
            INSERT INTO stocks (symbol, date, open, high, low, close, volume)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """
        self.execute_insert(query, (symbol, date, open_price, high, low, close, volume))
