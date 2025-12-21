"""Unit tests for database client security."""

from unittest.mock import MagicMock, patch

import pytest

from src.trend_report.database.client import DatabaseClient


class TestDatabaseSecurity:
    """Test database client security features."""

    def test_client_initialization_uses_env_vars(self):
        """Test that client reads from environment variables."""
        with patch.dict(
            "os.environ",
            {
                "DB_HOST": "test-host",
                "DB_PORT": "5433",
                "DB_NAME": "test-db",
                "DB_USER": "test-user",
                "DB_PASSWORD": "test-pass",
            },
        ):
            client = DatabaseClient()
            assert client.host == "test-host"
            assert client.port == 5433
            assert client.database == "test-db"
            assert client.user == "test-user"
            assert client.password == "test-pass"

    def test_client_accepts_explicit_params(self):
        """Test that explicit parameters override env vars."""
        client = DatabaseClient(
            host="explicit-host",
            port=9999,
            database="explicit-db",
            user="explicit-user",
            password="explicit-pass",
        )
        assert client.host == "explicit-host"
        assert client.port == 9999
        assert client.database == "explicit-db"
        assert client.user == "explicit-user"
        assert client.password == "explicit-pass"

    def test_cursor_context_manager_commits_on_success(self):
        """Test that cursor context manager commits on success."""
        client = DatabaseClient()
        mock_conn = MagicMock()
        mock_cursor = MagicMock()

        client._connection = mock_conn
        mock_conn.closed = False
        mock_conn.cursor.return_value = mock_cursor

        with client.cursor() as cur:
            assert cur == mock_cursor

        mock_conn.commit.assert_called_once()
        mock_cursor.close.assert_called_once()

    def test_cursor_context_manager_rolls_back_on_error(self):
        """Test that cursor context manager rolls back on error."""
        client = DatabaseClient()
        mock_conn = MagicMock()
        mock_cursor = MagicMock()

        client._connection = mock_conn
        mock_conn.closed = False
        mock_conn.cursor.return_value = mock_cursor

        with pytest.raises(RuntimeError), client.cursor():
            raise RuntimeError("Test error")

        mock_conn.rollback.assert_called_once()
        mock_cursor.close.assert_called_once()
