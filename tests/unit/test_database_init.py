"""Tests for database initialization utilities."""

from pathlib import Path
from unittest.mock import MagicMock, Mock, patch

from src.database.init_db import (
    get_alembic_config,
    initialize_database,
    reset_database,
    verify_database_schema,
)


class TestGetAlembicConfig:
    """Test suite for get_alembic_config function."""

    def test_returns_valid_config(self):
        """Test that get_alembic_config returns a valid Config object."""
        config = get_alembic_config()
        assert config is not None
        assert hasattr(config, "config_file_name")

    def test_config_has_correct_script_location(self):
        """Test that config has correct alembic script location."""
        config = get_alembic_config()
        script_location = config.get_main_option("script_location")
        assert "alembic" in script_location
        assert Path(script_location).exists()


class TestVerifyDatabaseSchema:
    """Test suite for verify_database_schema function."""

    @patch("src.database.init_db.create_engine")
    @patch("src.database.init_db.inspect")
    def test_verify_schema_all_tables_exist(self, mock_inspect, mock_create_engine):
        """Test schema verification when all tables exist."""
        # Mock inspector to return all required tables
        mock_inspector = Mock()
        mock_inspector.get_table_names.return_value = [
            "scrips",
            "stock_data",
            "indicators",
            "stock_profiles",
            "signal_history",
            "market_regimes",
        ]
        mock_inspect.return_value = mock_inspector

        # Mock engine
        mock_engine = Mock()
        mock_create_engine.return_value = mock_engine

        result = verify_database_schema()

        assert result is True
        mock_engine.dispose.assert_called_once()

    @patch("src.database.init_db.create_engine")
    @patch("src.database.init_db.inspect")
    def test_verify_schema_missing_tables(self, mock_inspect, mock_create_engine):
        """Test schema verification when some tables are missing."""
        # Mock inspector to return only some tables
        mock_inspector = Mock()
        mock_inspector.get_table_names.return_value = [
            "scrips",
            "stock_data",
        ]
        mock_inspect.return_value = mock_inspector

        # Mock engine
        mock_engine = Mock()
        mock_create_engine.return_value = mock_engine

        result = verify_database_schema()

        assert result is False
        mock_engine.dispose.assert_called_once()

    @patch("src.database.init_db.get_database_url")
    @patch("src.database.init_db.create_engine")
    def test_verify_schema_connection_error(self, mock_create_engine, mock_get_url):
        """Test schema verification when database connection fails."""
        mock_get_url.return_value = "postgresql://localhost/test"
        mock_create_engine.side_effect = Exception("Connection failed")

        result = verify_database_schema()

        assert result is False


class TestInitializeDatabase:
    """Test suite for initialize_database function."""

    @patch("src.database.init_db.verify_database_schema")
    @patch("src.database.init_db.command")
    @patch("src.database.init_db.get_alembic_config")
    @patch("src.database.init_db.create_engine")
    def test_initialize_success_with_upgrade(
        self, mock_create_engine, mock_get_config, mock_command, mock_verify
    ):
        """Test successful database initialization with migrations."""
        # Mock engine connection
        mock_engine = Mock()
        mock_conn = MagicMock()
        mock_conn.__enter__ = Mock(return_value=mock_conn)
        mock_conn.__exit__ = Mock(return_value=False)
        mock_result = Mock()
        mock_result.fetchone.return_value = (1,)
        mock_conn.execute.return_value = mock_result
        mock_engine.connect.return_value = mock_conn
        mock_create_engine.return_value = mock_engine

        # Mock alembic config
        mock_config = Mock()
        mock_get_config.return_value = mock_config

        # Mock verify returning True
        mock_verify.return_value = True

        result = initialize_database(upgrade=True)

        assert result is True
        mock_command.upgrade.assert_called_once_with(mock_config, "head")
        mock_verify.assert_called_once()
        mock_engine.dispose.assert_called_once()

    @patch("src.database.init_db.verify_database_schema")
    @patch("src.database.init_db.create_engine")
    def test_initialize_without_upgrade(self, mock_create_engine, mock_verify):
        """Test database initialization without running migrations."""
        # Mock engine connection
        mock_engine = Mock()
        mock_conn = MagicMock()
        mock_conn.__enter__ = Mock(return_value=mock_conn)
        mock_conn.__exit__ = Mock(return_value=False)
        mock_result = Mock()
        mock_result.fetchone.return_value = (1,)
        mock_conn.execute.return_value = mock_result
        mock_engine.connect.return_value = mock_conn
        mock_create_engine.return_value = mock_engine

        # Mock verify returning True
        mock_verify.return_value = True

        result = initialize_database(upgrade=False)

        assert result is True
        mock_verify.assert_called_once()
        mock_engine.dispose.assert_called_once()

    @patch("src.database.init_db.create_engine")
    def test_initialize_connection_failure(self, mock_create_engine):
        """Test initialization when database connection fails."""
        mock_create_engine.side_effect = Exception("Connection failed")

        result = initialize_database()

        assert result is False

    @patch("src.database.init_db.verify_database_schema")
    @patch("src.database.init_db.command")
    @patch("src.database.init_db.get_alembic_config")
    @patch("src.database.init_db.create_engine")
    def test_initialize_schema_verification_fails(
        self, mock_create_engine, mock_get_config, mock_command, mock_verify
    ):
        """Test initialization when schema verification fails."""
        # Mock engine connection
        mock_engine = Mock()
        mock_conn = MagicMock()
        mock_conn.__enter__ = Mock(return_value=mock_conn)
        mock_conn.__exit__ = Mock(return_value=False)
        mock_result = Mock()
        mock_result.fetchone.return_value = (1,)
        mock_conn.execute.return_value = mock_result
        mock_engine.connect.return_value = mock_conn
        mock_create_engine.return_value = mock_engine

        # Mock alembic config
        mock_config = Mock()
        mock_get_config.return_value = mock_config

        # Mock verify returning False
        mock_verify.return_value = False

        result = initialize_database(upgrade=True)

        assert result is False


class TestResetDatabase:
    """Test suite for reset_database function."""

    @patch("src.database.init_db.verify_database_schema")
    @patch("src.database.init_db.command")
    @patch("src.database.init_db.get_alembic_config")
    def test_reset_success(self, mock_get_config, mock_command, mock_verify):
        """Test successful database reset."""
        # Mock alembic config
        mock_config = Mock()
        mock_get_config.return_value = mock_config

        # Mock verify returning True
        mock_verify.return_value = True

        result = reset_database()

        assert result is True
        mock_command.downgrade.assert_called_once_with(mock_config, "base")
        mock_command.upgrade.assert_called_once_with(mock_config, "head")
        mock_verify.assert_called_once()

    @patch("src.database.init_db.get_alembic_config")
    def test_reset_downgrade_failure(self, mock_get_config):
        """Test reset when downgrade fails."""
        mock_config = Mock()
        mock_get_config.return_value = mock_config

        with patch("src.database.init_db.command") as mock_command:
            mock_command.downgrade.side_effect = Exception("Downgrade failed")

            result = reset_database()

            assert result is False

    @patch("src.database.init_db.verify_database_schema")
    @patch("src.database.init_db.command")
    @patch("src.database.init_db.get_alembic_config")
    def test_reset_verification_fails(self, mock_get_config, mock_command, mock_verify):
        """Test reset when final verification fails."""
        # Mock alembic config
        mock_config = Mock()
        mock_get_config.return_value = mock_config

        # Mock verify returning False
        mock_verify.return_value = False

        result = reset_database()

        assert result is False
        mock_command.downgrade.assert_called_once()
        mock_command.upgrade.assert_called_once()
