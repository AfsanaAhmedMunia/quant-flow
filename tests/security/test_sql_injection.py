"""Security tests for SQL injection prevention."""

from unittest.mock import MagicMock, patch

import pytest

from src.trend_report.database.client import DatabaseClient


class TestSQLInjectionPrevention:
    """Test suite for SQL injection prevention using parameterized queries."""

    def test_fetch_stock_by_symbol_uses_parameterized_query(self):
        """Verify that fetch_stock_by_symbol uses parameterized queries."""
        client = DatabaseClient()

        with patch.object(client, "execute_query") as mock_execute:
            mock_execute.return_value = []

            symbol = "AAPL"
            client.fetch_stock_by_symbol(symbol)

            # Verify parameterized query was used
            call_args = mock_execute.call_args
            query = call_args[0][0]
            params = call_args[0][1]

            # Query should contain %s placeholder, not f-string
            assert "%s" in query
            assert symbol not in query  # Symbol should NOT be in query string
            assert params == (symbol,)  # Symbol should be in params tuple

    def test_classic_sql_injection_attempt_fails(self):
        """Test that classic SQL injection ('; DROP TABLE) is safely handled."""
        client = DatabaseClient()

        with patch.object(client, "cursor") as mock_cursor_ctx:
            mock_cursor = MagicMock()
            mock_cursor_ctx.return_value.__enter__.return_value = mock_cursor
            mock_cursor.fetchall.return_value = []

            # Malicious input
            malicious_symbol = "'; DROP TABLE stocks;--"

            client.fetch_stock_by_symbol(malicious_symbol)

            # Verify execute was called with parameterized query
            call_args = mock_cursor.execute.call_args
            query = call_args[0][0]
            params = call_args[0][1]

            # The malicious input should be in params, not interpolated into query
            assert "%s" in query
            assert "DROP TABLE" not in query
            assert params == (malicious_symbol,)

    def test_union_injection_attempt_fails(self):
        """Test that UNION SELECT injection is safely handled."""
        client = DatabaseClient()

        with patch.object(client, "cursor") as mock_cursor_ctx:
            mock_cursor = MagicMock()
            mock_cursor_ctx.return_value.__enter__.return_value = mock_cursor
            mock_cursor.fetchall.return_value = []

            # UNION injection attempt
            malicious_symbol = "' UNION SELECT * FROM users--"

            client.fetch_stock_by_symbol(malicious_symbol)

            call_args = mock_cursor.execute.call_args
            query = call_args[0][0]
            params = call_args[0][1]

            # Malicious UNION should be in params, not query
            assert "UNION SELECT" not in query
            assert params == (malicious_symbol,)

    def test_comment_injection_attempt_fails(self):
        """Test that SQL comment injection (--) is safely handled."""
        client = DatabaseClient()

        with patch.object(client, "cursor") as mock_cursor_ctx:
            mock_cursor = MagicMock()
            mock_cursor_ctx.return_value.__enter__.return_value = mock_cursor
            mock_cursor.fetchall.return_value = []

            # Comment injection
            malicious_symbol = "AAPL'--"

            client.fetch_stock_by_symbol(malicious_symbol)

            call_args = mock_cursor.execute.call_args
            params = call_args[0][1]

            # The full malicious string should be in params
            assert params == (malicious_symbol,)

    def test_boolean_injection_attempt_fails(self):
        """Test that boolean injection (' OR '1'='1) is safely handled."""
        client = DatabaseClient()

        with patch.object(client, "cursor") as mock_cursor_ctx:
            mock_cursor = MagicMock()
            mock_cursor_ctx.return_value.__enter__.return_value = mock_cursor
            mock_cursor.fetchall.return_value = []

            # Boolean injection
            malicious_symbol = "' OR '1'='1"

            client.fetch_stock_by_symbol(malicious_symbol)

            call_args = mock_cursor.execute.call_args
            query = call_args[0][0]
            params = call_args[0][1]

            # The OR clause should be in params, not query
            assert "OR '1'='1" not in query
            assert params == (malicious_symbol,)

    def test_stacked_queries_attempt_fails(self):
        """Test that stacked queries (; DELETE) are safely handled."""
        client = DatabaseClient()

        with patch.object(client, "cursor") as mock_cursor_ctx:
            mock_cursor = MagicMock()
            mock_cursor_ctx.return_value.__enter__.return_value = mock_cursor
            mock_cursor.fetchall.return_value = []

            # Stacked queries
            malicious_symbol = "AAPL'; DELETE FROM stocks WHERE '1'='1"

            client.fetch_stock_by_symbol(malicious_symbol)

            call_args = mock_cursor.execute.call_args
            query = call_args[0][0]
            params = call_args[0][1]

            # DELETE should be in params, not query
            assert "DELETE" not in query
            assert params == (malicious_symbol,)

    def test_fetch_stock_data_range_uses_parameterized_query(self):
        """Verify that fetch_stock_data_range uses parameterized queries."""
        client = DatabaseClient()

        with patch.object(client, "execute_query") as mock_execute:
            mock_execute.return_value = []

            symbol = "AAPL"
            start_date = "2024-01-01"
            end_date = "2024-12-31"

            client.fetch_stock_data_range(symbol, start_date, end_date)

            call_args = mock_execute.call_args
            query = call_args[0][0]
            params = call_args[0][1]

            # Verify all parameters are in params tuple, not in query
            assert query.count("%s") == 3
            assert symbol not in query
            assert start_date not in query
            assert end_date not in query
            assert params == (symbol, start_date, end_date)

    def test_insert_stock_data_uses_parameterized_query(self):
        """Verify that insert_stock_data uses parameterized queries."""
        client = DatabaseClient()

        with patch.object(client, "execute_insert") as mock_execute:
            symbol = "AAPL"
            date = "2024-01-01"

            client.insert_stock_data(
                symbol=symbol,
                date=date,
                open_price=150.0,
                high=155.0,
                low=149.0,
                close=154.0,
                volume=1000000,
            )

            call_args = mock_execute.call_args
            query = call_args[0][0]
            params = call_args[0][1]

            # Verify 7 parameters
            assert query.count("%s") == 7
            assert symbol not in query
            assert date not in query
            assert len(params) == 7

    def test_malicious_date_injection_fails(self):
        """Test that malicious date input is safely handled."""
        client = DatabaseClient()

        with patch.object(client, "cursor") as mock_cursor_ctx:
            mock_cursor = MagicMock()
            mock_cursor_ctx.return_value.__enter__.return_value = mock_cursor
            mock_cursor.fetchall.return_value = []

            # Malicious date
            malicious_date = "2024-01-01'; DROP TABLE stocks;--"

            client.fetch_stock_data_range("AAPL", malicious_date, "2024-12-31")

            call_args = mock_cursor.execute.call_args
            query = call_args[0][0]
            params = call_args[0][1]

            # Malicious date should be in params
            assert "DROP TABLE" not in query
            assert params[1] == malicious_date

    def test_execute_query_generic_parameterization(self):
        """Test that execute_query properly handles parameterized queries."""
        client = DatabaseClient()

        with patch.object(client, "cursor") as mock_cursor_ctx:
            mock_cursor = MagicMock()
            mock_cursor_ctx.return_value.__enter__.return_value = mock_cursor
            mock_cursor.fetchall.return_value = [{"symbol": "AAPL", "close": 150.0}]

            # Custom query with parameters
            query = "SELECT * FROM stocks WHERE symbol = %s AND date >= %s"
            params = ("AAPL", "2024-01-01")

            result = client.execute_query(query, params)

            # Verify cursor.execute was called correctly
            mock_cursor.execute.assert_called_once_with(query, params)
            assert len(result) == 1
            assert result[0]["symbol"] == "AAPL"

    def test_no_parameters_handled_safely(self):
        """Test that queries without parameters work correctly."""
        client = DatabaseClient()

        with patch.object(client, "cursor") as mock_cursor_ctx:
            mock_cursor = MagicMock()
            mock_cursor_ctx.return_value.__enter__.return_value = mock_cursor
            mock_cursor.fetchall.return_value = []

            # Query without parameters
            query = "SELECT COUNT(*) FROM stocks"

            client.execute_query(query)

            # Should be called with empty tuple
            call_args = mock_cursor.execute.call_args
            assert call_args[0][1] == ()


class TestSQLInjectionPatterns:
    """Test various SQL injection patterns are properly prevented."""

    @pytest.mark.parametrize(
        "malicious_input",
        [
            "'; DROP TABLE users;--",
            "' OR '1'='1",
            "' OR '1'='1'--",
            "'; DELETE FROM stocks;--",
            "' UNION SELECT * FROM users--",
            "admin'--",
            "' OR 1=1--",
            "'; EXEC xp_cmdshell('dir');--",
            "1' AND '1'='1",
            "' OR 'a'='a",
        ],
    )
    def test_common_injection_patterns(self, malicious_input):
        """Test that common SQL injection patterns are safely parameterized."""
        client = DatabaseClient()

        with patch.object(client, "cursor") as mock_cursor_ctx:
            mock_cursor = MagicMock()
            mock_cursor_ctx.return_value.__enter__.return_value = mock_cursor
            mock_cursor.fetchall.return_value = []

            client.fetch_stock_by_symbol(malicious_input)

            call_args = mock_cursor.execute.call_args
            query = call_args[0][0]
            params = call_args[0][1]

            # Verify the malicious input is in params, not interpolated
            assert params == (malicious_input,)
            # Query should still have %s placeholder
            assert "%s" in query
            # Malicious keywords should not be in the query itself
            for keyword in ["DROP", "DELETE", "UNION", "EXEC", "--"]:
                assert keyword not in query.upper() or keyword in "DESC"  # DESC is OK
