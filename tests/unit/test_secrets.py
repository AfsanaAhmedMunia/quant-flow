"""Tests for secrets management module."""

import os
from unittest.mock import patch

import pytest

from src.utils.secrets import Secrets, SecretsError, get_secret


class TestSecretsLoading:
    """Tests for loading secrets from environment."""

    def test_load_from_env_file(self, tmp_path):
        """Test loading secrets from .env file."""
        # Create a test .env file
        env_file = tmp_path / ".env"
        env_file.write_text(
            "TEST_SECRET=secret_value\nDATABASE_URL=postgresql://test\n"
        )  # pragma: allowlist secret

        # Reset loaded flag
        Secrets._loaded = False

        with patch.dict(os.environ, {"TEST_SECRET": "secret_value"}):  # pragma: allowlist secret
            # Load the file
            Secrets.load(env_file)

            # Verify secret is loaded
            assert os.getenv("TEST_SECRET") == "secret_value"  # pragma: allowlist secret

    def test_load_nonexistent_file_raises_error(self, tmp_path):
        """Test that loading a nonexistent file raises error."""
        Secrets._loaded = False
        nonexistent = tmp_path / "nonexistent.env"

        with pytest.raises(SecretsError, match="Environment file not found"):
            Secrets.load(nonexistent)

    def test_load_only_once(self, tmp_path):
        """Test that load() only loads once even if called multiple times."""
        env_file = tmp_path / ".env"
        env_file.write_text("TEST_KEY=value1\n")

        with patch.dict(os.environ, {"TEST_KEY": "value1"}):
            Secrets._loaded = False
            Secrets.load(env_file)

            # Modify file
            env_file.write_text("TEST_KEY=value2\n")

            # Second load should be no-op
            Secrets.load(env_file)

            # Value should still be from first load
            assert os.getenv("TEST_KEY") == "value1"


class TestGetSecret:
    """Tests for getting individual secrets."""

    def test_get_existing_secret(self):
        """Test getting an existing secret."""
        with patch.dict(os.environ, {"MY_SECRET": "secret123"}):
            result = Secrets.get("MY_SECRET")
            assert result == "secret123"

    def test_get_missing_secret_with_default(self):
        """Test getting a missing secret returns default."""
        with patch.dict(os.environ, {}, clear=True):
            result = Secrets.get("MISSING_SECRET", default="default_value")
            assert result == "default_value"

    def test_get_missing_required_secret_raises_error(self):
        """Test that missing required secret raises error."""
        with (
            patch.dict(os.environ, {}, clear=True),
            pytest.raises(SecretsError, match="Required secret 'REQUIRED_KEY' not found"),
        ):
            Secrets.get("REQUIRED_KEY", required=True)

    def test_convenience_function(self):
        """Test the convenience get_secret() function."""
        with patch.dict(os.environ, {"CONV_SECRET": "value"}):
            result = get_secret("CONV_SECRET")
            assert result == "value"


class TestDatabaseURL:
    """Tests for database URL retrieval."""

    def test_get_database_url_success(self):
        """Test getting database URL when set."""
        with patch.dict(
            os.environ, {"DATABASE_URL": "postgresql://localhost/db"}
        ):  # pragma: allowlist secret
            url = Secrets.get_database_url()
            assert url == "postgresql://localhost/db"

    def test_get_database_url_missing_raises_error(self):
        """Test that missing DATABASE_URL raises error."""
        with (
            patch.dict(os.environ, {}, clear=True),
            pytest.raises(SecretsError, match="DATABASE_URL not set"),
        ):
            Secrets.get_database_url()


class TestSecretKey:
    """Tests for secret key retrieval."""

    def test_get_secret_key_success(self):
        """Test getting secret key when properly set."""
        with patch.dict(os.environ, {"SECRET_KEY": "a" * 64}):  # pragma: allowlist secret
            key = Secrets.get_secret_key()
            assert key == "a" * 64

    def test_get_secret_key_missing_raises_error(self):
        """Test that missing SECRET_KEY raises error."""
        with (
            patch.dict(os.environ, {}, clear=True),
            pytest.raises(SecretsError, match="SECRET_KEY not set"),
        ):
            Secrets.get_secret_key()

    def test_get_secret_key_default_placeholder_raises_error(self):
        """Test that default placeholder SECRET_KEY raises error."""
        with (
            patch.dict(
                os.environ,
                {"SECRET_KEY": "your-secret-key-here-generate-with-openssl-rand-hex-32"},
            ),
            pytest.raises(SecretsError, match="using default placeholder"),
        ):
            Secrets.get_secret_key()


class TestAPIKeys:
    """Tests for API key retrieval."""

    def test_get_api_key_success(self):
        """Test getting API key when set."""
        with patch.dict(os.environ, {"OPENAI_API_KEY": "sk-test123"}):
            key = Secrets.get_api_key("OPENAI")
            assert key == "sk-test123"

    def test_get_api_key_case_insensitive(self):
        """Test that service name is case-insensitive."""
        with patch.dict(os.environ, {"ALPHA_VANTAGE_API_KEY": "av-test"}):
            key = Secrets.get_api_key("alpha_vantage")
            assert key == "av-test"

    def test_get_api_key_missing_required_raises_error(self):
        """Test that missing required API key raises error."""
        with patch.dict(os.environ, {}, clear=True), pytest.raises(SecretsError):
            Secrets.get_api_key("MISSING_SERVICE")

    def test_get_api_key_optional_returns_none(self):
        """Test that missing optional API key returns None."""
        with patch.dict(os.environ, {}, clear=True):
            key = Secrets.get_api_key("OPTIONAL_SERVICE", required=False)
            assert key is None


class TestEnvironmentChecks:
    """Tests for environment checking functions."""

    def test_is_production_true(self):
        """Test is_production() returns True in production."""
        with patch.dict(os.environ, {"APP_ENV": "production"}):
            assert Secrets.is_production() is True

    def test_is_production_false(self):
        """Test is_production() returns False in non-production."""
        with patch.dict(os.environ, {"APP_ENV": "development"}):
            assert Secrets.is_production() is False

    def test_is_production_default_false(self):
        """Test is_production() defaults to False."""
        with patch.dict(os.environ, {}, clear=True):
            assert Secrets.is_production() is False

    @pytest.mark.parametrize(
        "debug_value,expected",
        [
            ("true", True),
            ("True", True),
            ("TRUE", True),
            ("1", True),
            ("yes", True),
            ("on", True),
            ("false", False),
            ("False", False),
            ("0", False),
            ("no", False),
            ("off", False),
        ],
    )
    def test_is_debug(self, debug_value, expected):
        """Test is_debug() with various values."""
        with patch.dict(os.environ, {"DEBUG": debug_value}):
            assert Secrets.is_debug() is expected

    def test_is_debug_default_false(self):
        """Test is_debug() defaults to False."""
        with patch.dict(os.environ, {}, clear=True):
            assert Secrets.is_debug() is False


class TestValidateAll:
    """Tests for validate_all() method."""

    def test_validate_all_success(self, tmp_path):
        """Test that validate_all() passes with all required secrets."""
        env_file = tmp_path / ".env"
        env_file.write_text(  # pragma: allowlist secret
            "DATABASE_URL=postgresql://test\n"
            "SECRET_KEY=0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef\n"
        )

        with patch.dict(
            os.environ,
            {  # pragma: allowlist secret
                "DATABASE_URL": "postgresql://test",
                "SECRET_KEY": "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef",
            },
            clear=True,
        ):
            Secrets._loaded = False
            Secrets.load(env_file)

            # Should not raise
            Secrets.validate_all()

    def test_validate_all_missing_database_url(self, tmp_path):
        """Test that validate_all() fails with missing DATABASE_URL."""
        env_file = tmp_path / ".env"
        env_file.write_text("SECRET_KEY=0123456789abcdef\n")  # pragma: allowlist secret

        Secrets._loaded = False

        with patch.dict(os.environ, {}, clear=True):
            Secrets.load(env_file)

            with pytest.raises(SecretsError, match="Missing required secrets: DATABASE_URL"):
                Secrets.validate_all()

    def test_validate_all_missing_secret_key(self, tmp_path):
        """Test that validate_all() fails with missing SECRET_KEY."""
        env_file = tmp_path / ".env"
        env_file.write_text("DATABASE_URL=postgresql://test\n")  # pragma: allowlist secret

        Secrets._loaded = False

        with patch.dict(os.environ, {}, clear=True):
            Secrets.load(env_file)

            with pytest.raises(SecretsError, match="Missing required secrets: SECRET_KEY"):
                Secrets.validate_all()

    def test_validate_all_default_secret_key(self, tmp_path):
        """Test that validate_all() fails with default placeholder SECRET_KEY."""
        env_file = tmp_path / ".env"
        env_file.write_text(  # pragma: allowlist secret
            "DATABASE_URL=postgresql://test\n"
            "SECRET_KEY=your-secret-key-here-generate-with-openssl-rand-hex-32\n"
        )

        Secrets._loaded = False

        with patch.dict(os.environ, {}, clear=True):
            Secrets.load(env_file)

            with pytest.raises(SecretsError, match="Missing required secrets: SECRET_KEY"):
                Secrets.validate_all()
