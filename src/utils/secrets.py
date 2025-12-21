"""Secure secrets management using environment variables.

This module provides a centralized way to load and validate secrets from
environment variables. All secrets should be loaded through this module
to ensure consistent error handling and validation.
"""

import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv


class SecretsError(Exception):
    """Raised when a required secret is missing or invalid."""


class Secrets:
    """Manages loading and validation of application secrets."""

    _loaded = False

    @classmethod
    def load(cls, env_file: str | Path | None = None) -> None:
        """Load secrets from environment file.

        Args:
            env_file: Path to .env file. If None, uses default .env in project root.

        Raises:
            SecretsError: If environment file doesn't exist
        """
        if cls._loaded:
            return

        if env_file is None:
            # Find .env in project root (3 levels up from this file)
            env_file = Path(__file__).parent.parent.parent / ".env"

        if not Path(env_file).exists():
            raise SecretsError(
                f"Environment file not found: {env_file}. "
                "Copy .env.example to .env and fill in your secrets."
            )

        load_dotenv(env_file)
        cls._loaded = True

    @staticmethod
    def get(key: str, default: Any = None, required: bool = False) -> str | None:
        """Get a secret from environment variables.

        Args:
            key: Environment variable name
            default: Default value if not found
            required: If True, raise error if secret is missing

        Returns:
            Secret value or default

        Raises:
            SecretsError: If required secret is missing

        Example:
            >>> db_password = Secrets.get("DATABASE_PASSWORD", required=True)
            >>> api_key = Secrets.get("OPTIONAL_API_KEY", default="test_key")
        """
        value = os.getenv(key, default)

        if required and value is None:
            raise SecretsError(
                f"Required secret '{key}' not found in environment. " f"Add it to your .env file."
            )

        return value

    @staticmethod
    def get_database_url() -> str:
        """Get database connection URL.

        Returns:
            Database URL

        Raises:
            SecretsError: If DATABASE_URL is not set
        """
        url = os.getenv("DATABASE_URL")
        if not url:
            raise SecretsError(
                "DATABASE_URL not set. Add it to your .env file. "
                "Example: postgresql://user:password@localhost:5432/dbname"  # pragma: allowlist secret
            )
        return url

    @staticmethod
    def get_secret_key() -> str:
        """Get application secret key for JWT signing, etc.

        Returns:
            Secret key

        Raises:
            SecretsError: If SECRET_KEY is not set or is the default placeholder
        """
        key = os.getenv("SECRET_KEY")
        if not key or key == "your-secret-key-here-generate-with-openssl-rand-hex-32":
            raise SecretsError(
                "SECRET_KEY not set or using default placeholder. "
                "Generate a secure key with: openssl rand -hex 32"
            )
        return key

    @staticmethod
    def get_api_key(service: str, required: bool = True) -> str | None:
        """Get API key for external service.

        Args:
            service: Service name (e.g., 'OPENAI', 'ALPHA_VANTAGE')
            required: If True, raise error if API key is missing

        Returns:
            API key or None

        Raises:
            SecretsError: If required API key is missing

        Example:
            >>> openai_key = Secrets.get_api_key("OPENAI")
            >>> alpha_key = Secrets.get_api_key("ALPHA_VANTAGE", required=False)
        """
        key_name = f"{service.upper()}_API_KEY"
        return Secrets.get(key_name, required=required)

    @staticmethod
    def is_production() -> bool:
        """Check if running in production environment.

        Returns:
            True if APP_ENV is 'production'
        """
        return os.getenv("APP_ENV", "development").lower() == "production"

    @staticmethod
    def is_debug() -> bool:
        """Check if debug mode is enabled.

        Returns:
            True if DEBUG is true
        """
        debug = os.getenv("DEBUG", "false").lower()
        return debug in ("true", "1", "yes", "on")

    @classmethod
    def validate_all(cls) -> None:
        """Validate that all required secrets are present.

        This should be called at application startup to fail fast
        if configuration is incomplete.

        Raises:
            SecretsError: If any required secret is missing
        """
        # Ensure environment file is loaded
        cls.load()

        # Check required secrets
        required_secrets = [
            "DATABASE_URL",
            "SECRET_KEY",
        ]

        missing = []
        for key in required_secrets:
            value = os.getenv(key)
            if not value or (
                key == "SECRET_KEY"
                and value == "your-secret-key-here-generate-with-openssl-rand-hex-32"
            ):
                missing.append(key)

        if missing:
            raise SecretsError(
                f"Missing required secrets: {', '.join(missing)}. "
                "Update your .env file with valid values."
            )


# Convenience function for quick secret access
def get_secret(key: str, default: Any = None, required: bool = False) -> str | None:
    """Get a secret from environment variables.

    This is a convenience wrapper around Secrets.get().

    Args:
        key: Environment variable name
        default: Default value if not found
        required: If True, raise error if secret is missing

    Returns:
        Secret value or default

    Example:
        >>> from src.utils.secrets import get_secret
        >>> api_key = get_secret("API_KEY", required=True)
    """
    return Secrets.get(key, default, required)
