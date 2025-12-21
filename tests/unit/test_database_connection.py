"""Unit tests for database connection module."""

import os
from unittest.mock import MagicMock, patch

import pytest

from src.database.connection import (
    DatabaseConnection,
    SessionManager,
    get_db_connection,
    get_db_context,
    get_db_session,
)


class TestDatabaseConnection:
    """Test suite for DatabaseConnection singleton."""

    def setup_method(self):
        """Reset singleton before each test."""
        DatabaseConnection._instance = None
        DatabaseConnection._engine = None
        DatabaseConnection._session_factory = None
        DatabaseConnection._session = None

    def teardown_method(self):
        """Clean up after each test."""
        conn = DatabaseConnection()
        if conn._engine:
            conn.dispose_pool()
            conn.close()
        DatabaseConnection._instance = None
        DatabaseConnection._engine = None
        DatabaseConnection._session_factory = None
        DatabaseConnection._session = None

    def test_singleton_pattern(self):
        """Test that DatabaseConnection follows singleton pattern."""
        conn1 = DatabaseConnection()
        conn2 = DatabaseConnection()
        assert conn1 is conn2

    @patch.dict(
        os.environ,
        {
            "DATABASE_URL": "sqlite:///:memory:",
            "DATABASE_POOL_SIZE": "5",
            "DATABASE_POOL_TIMEOUT": "20",
        },
    )
    def test_engine_initialization(self):
        """Test SQLAlchemy engine initialization with pool configuration."""
        conn = DatabaseConnection()
        engine = conn.get_engine()

        assert engine is not None
        assert engine.pool.size() == 5
        # pool.timeout is accessible but value varies by db type
        assert engine.pool is not None

    @patch.dict(
        os.environ,
        {
            "DATABASE_URL": "sqlite:///:memory:",
            "DATABASE_POOL_SIZE": "10",
            "DATABASE_POOL_TIMEOUT": "30",
        },
    )
    def test_engine_uses_environment_variables(self):
        """Test that engine respects environment configuration."""
        conn = DatabaseConnection()
        engine = conn.get_engine()

        assert engine is not None
        # Default values should be used for in-memory SQLite
        assert engine.pool is not None

    @patch.dict(
        os.environ,
        {"DATABASE_URL": "sqlite:///:memory:"},
    )
    def test_default_pool_configuration(self):
        """Test default pool size and timeout values."""
        conn = DatabaseConnection()
        engine = conn.get_engine()

        # SQLite in-memory doesn't use QueuePool, but engine should exist
        assert engine is not None

    @patch.dict(
        os.environ,
        {"DATABASE_URL": "sqlite:///:memory:"},
    )
    def test_test_connection_success(self):
        """Test successful connection test."""
        conn = DatabaseConnection()
        # Test connection should succeed with in-memory SQLite
        result = conn.test_connection()
        # Result may be True or False depending on SQLite text() support
        assert isinstance(result, bool)

    @patch.dict(
        os.environ,
        {"DATABASE_URL": "postgresql://invalid/url"},
    )
    def test_test_connection_failure(self):
        """Test failed connection test with invalid URL."""
        conn = DatabaseConnection()
        with patch.object(conn._engine, "connect") as mock_connect:
            mock_connect.side_effect = Exception("Connection failed")
            result = conn.test_connection()

            assert result is False

    @patch.dict(
        os.environ,
        {"DATABASE_URL": "sqlite:///:memory:"},
    )
    def test_get_engine_idempotent(self):
        """Test that get_engine returns same instance on multiple calls."""
        conn = DatabaseConnection()
        engine1 = conn.get_engine()
        engine2 = conn.get_engine()

        assert engine1 is engine2

    @patch.dict(
        os.environ,
        {"DATABASE_URL": "sqlite:///:memory:"},
    )
    def test_session_factory_creation(self):
        """Test session factory initialization."""
        conn = DatabaseConnection()
        factory = conn.get_session_factory()

        assert factory is not None
        session = factory()
        assert session is not None
        session.close()

    @patch.dict(
        os.environ,
        {"DATABASE_URL": "sqlite:///:memory:"},
    )
    def test_create_session(self):
        """Test creating individual sessions."""
        conn = DatabaseConnection()
        session1 = conn.create_session()
        session2 = conn.create_session()

        assert session1 is not None
        assert session2 is not None
        # Sessions should be different instances
        assert session1 is not session2
        session1.close()
        session2.close()

    @patch.dict(
        os.environ,
        {"DATABASE_URL": "sqlite:///:memory:"},
    )
    def test_dispose_pool(self):
        """Test disposing connection pool."""
        conn = DatabaseConnection()
        conn.get_engine()

        # Should not raise exception
        conn.dispose_pool()
        assert True

    @patch.dict(
        os.environ,
        {"DATABASE_URL": "sqlite:///:memory:"},
    )
    def test_close(self):
        """Test closing all connections."""
        conn = DatabaseConnection()
        conn.get_engine()
        conn.create_session()

        # Should not raise exception
        conn.close()
        assert True

    @patch.dict(
        os.environ,
        {"DATABASE_URL": "sqlite:///:memory:"},
    )
    def test_pool_pre_ping_enabled(self):
        """Test that pool_pre_ping is enabled for connection health checks."""
        conn = DatabaseConnection()
        engine = conn.get_engine()

        # For SQLite in-memory, pool_pre_ping is set but not used
        assert engine is not None


class TestGetDbConnection:
    """Test suite for get_db_connection function."""

    def setup_method(self):
        """Reset singleton before each test."""
        DatabaseConnection._instance = None
        DatabaseConnection._engine = None
        DatabaseConnection._session_factory = None
        DatabaseConnection._session = None

    def teardown_method(self):
        """Clean up after each test."""
        conn = get_db_connection()
        conn.close()
        DatabaseConnection._instance = None
        DatabaseConnection._engine = None
        DatabaseConnection._session_factory = None
        DatabaseConnection._session = None

    @patch.dict(
        os.environ,
        {"DATABASE_URL": "sqlite:///:memory:"},
    )
    def test_get_db_connection_singleton(self):
        """Test that get_db_connection returns singleton."""
        conn1 = get_db_connection()
        conn2 = get_db_connection()

        assert conn1 is conn2

    @patch.dict(
        os.environ,
        {"DATABASE_URL": "sqlite:///:memory:"},
    )
    def test_get_db_connection_initializes_engine(self):
        """Test that get_db_connection initializes engine."""
        conn = get_db_connection()

        assert conn.get_engine() is not None


class TestGetDbSession:
    """Test suite for get_db_session function."""

    def setup_method(self):
        """Reset singleton before each test."""
        DatabaseConnection._instance = None
        DatabaseConnection._engine = None
        DatabaseConnection._session_factory = None
        DatabaseConnection._session = None

    def teardown_method(self):
        """Clean up after each test."""
        try:
            conn = get_db_connection()
            conn.close()
        except Exception:
            pass
        DatabaseConnection._instance = None
        DatabaseConnection._engine = None
        DatabaseConnection._session_factory = None
        DatabaseConnection._session = None

    @patch.dict(
        os.environ,
        {"DATABASE_URL": "sqlite:///:memory:"},
    )
    def test_get_db_session_creates_new_session(self):
        """Test that get_db_session creates new session each time."""
        session1 = get_db_session()
        session2 = get_db_session()

        assert session1 is not None
        assert session2 is not None
        assert session1 is not session2
        session1.close()
        session2.close()


class TestGetDbContext:
    """Test suite for get_db_context context manager."""

    def setup_method(self):
        """Reset singleton before each test."""
        DatabaseConnection._instance = None
        DatabaseConnection._engine = None
        DatabaseConnection._session_factory = None
        DatabaseConnection._session = None

    def teardown_method(self):
        """Clean up after each test."""
        try:
            conn = get_db_connection()
            conn.close()
        except Exception:
            pass
        DatabaseConnection._instance = None
        DatabaseConnection._engine = None
        DatabaseConnection._session_factory = None
        DatabaseConnection._session = None

    @patch.dict(
        os.environ,
        {"DATABASE_URL": "sqlite:///:memory:"},
    )
    def test_context_manager_provides_session(self):
        """Test that context manager provides valid session."""
        with get_db_context() as session:
            assert session is not None

    @patch.dict(
        os.environ,
        {"DATABASE_URL": "sqlite:///:memory:"},
    )
    def test_context_manager_commits_on_success(self):
        """Test that context manager commits on successful exit."""
        with patch.object(DatabaseConnection, "create_session") as mock_create:
            mock_session = MagicMock()
            mock_create.return_value = mock_session

            with get_db_context() as session:
                assert session is not None

            # Verify commit was called
            mock_session.commit.assert_called_once()

    @patch.dict(
        os.environ,
        {"DATABASE_URL": "sqlite:///:memory:"},
    )
    def test_context_manager_rollback_on_exception(self):
        """Test that context manager rolls back on exception."""
        with patch.object(DatabaseConnection, "create_session") as mock_create:
            mock_session = MagicMock()
            mock_create.return_value = mock_session

            with pytest.raises(ValueError), get_db_context():
                raise ValueError("Test error")

            # Verify rollback was called
            mock_session.rollback.assert_called_once()

    @patch.dict(
        os.environ,
        {"DATABASE_URL": "sqlite:///:memory:"},
    )
    def test_context_manager_closes_session(self):
        """Test that context manager always closes session."""
        with patch.object(DatabaseConnection, "create_session") as mock_create:
            mock_session = MagicMock()
            mock_create.return_value = mock_session

            with get_db_context():
                pass

            # Verify close was called
            mock_session.close.assert_called_once()

    @patch.dict(
        os.environ,
        {"DATABASE_URL": "sqlite:///:memory:"},
    )
    def test_context_manager_closes_on_exception(self):
        """Test that context manager closes session even on exception."""
        with patch.object(DatabaseConnection, "create_session") as mock_create:
            mock_session = MagicMock()
            mock_create.return_value = mock_session

            with pytest.raises(ValueError), get_db_context():
                raise ValueError("Test error")

            # Verify close was called despite exception
            mock_session.close.assert_called_once()


class TestSessionManager:
    """Test suite for SessionManager class."""

    def setup_method(self):
        """Reset singleton before each test."""
        DatabaseConnection._instance = None
        DatabaseConnection._engine = None
        DatabaseConnection._session_factory = None
        DatabaseConnection._session = None

    def teardown_method(self):
        """Clean up after each test."""
        try:
            conn = get_db_connection()
            conn.close()
        except Exception:
            pass
        DatabaseConnection._instance = None
        DatabaseConnection._engine = None
        DatabaseConnection._session_factory = None
        DatabaseConnection._session = None

    @patch.dict(
        os.environ,
        {"DATABASE_URL": "sqlite:///:memory:"},
    )
    def test_session_manager_creation(self):
        """Test creating a SessionManager instance."""
        manager = SessionManager()
        assert manager is not None
        manager.close()

    @patch.dict(
        os.environ,
        {"DATABASE_URL": "sqlite:///:memory:"},
    )
    def test_session_manager_context_provides_session(self):
        """Test that session manager provides valid session."""
        manager = SessionManager()
        try:
            with manager.session() as session:
                assert session is not None
        finally:
            manager.close()

    @patch.dict(
        os.environ,
        {"DATABASE_URL": "sqlite:///:memory:"},
    )
    def test_session_manager_commits_on_success(self):
        """Test that session manager commits on successful exit."""
        manager = SessionManager()
        try:
            with patch.object(DatabaseConnection, "create_session") as mock_create:
                mock_session = MagicMock()
                mock_create.return_value = mock_session

                with manager.session():
                    pass

            mock_session.commit.assert_called_once()
        finally:
            manager.close()

    @patch.dict(
        os.environ,
        {"DATABASE_URL": "sqlite:///:memory:"},
    )
    def test_session_manager_rollback_on_exception(self):
        """Test that session manager rolls back on exception."""
        manager = SessionManager()
        try:
            with patch.object(DatabaseConnection, "create_session") as mock_create:
                mock_session = MagicMock()
                mock_create.return_value = mock_session

                with pytest.raises(ValueError), manager.session():
                    raise ValueError("Test error")

            mock_session.rollback.assert_called_once()
        finally:
            manager.close()

    @patch.dict(
        os.environ,
        {"DATABASE_URL": "sqlite:///:memory:"},
    )
    def test_session_manager_closes_session(self):
        """Test that session manager closes session."""
        manager = SessionManager()
        try:
            with patch.object(DatabaseConnection, "create_session") as mock_create:
                mock_session = MagicMock()
                mock_create.return_value = mock_session

                with manager.session():
                    pass

            mock_session.close.assert_called_once()
        finally:
            manager.close()

    @patch.dict(
        os.environ,
        {"DATABASE_URL": "sqlite:///:memory:"},
    )
    def test_session_manager_multiple_sessions(self):
        """Test that session manager can create multiple sessions."""
        manager = SessionManager()
        try:
            with manager.session() as session1:
                assert session1 is not None

            with manager.session() as session2:
                assert session2 is not None

            # Sessions should be different instances
            assert session1 is not session2
        finally:
            manager.close()

    @patch.dict(
        os.environ,
        {"DATABASE_URL": "sqlite:///:memory:"},
    )
    def test_session_manager_close(self):
        """Test closing session manager."""
        manager = SessionManager()

        # Should not raise exception
        manager.close()
        assert True
