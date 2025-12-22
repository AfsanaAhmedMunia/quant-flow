"""Database initialization utilities.

This module provides utilities for initializing and setting up the database,
including schema creation and verification.
"""

import logging
import sys
from pathlib import Path

from sqlalchemy import create_engine, inspect, text

from alembic import command  # type: ignore[attr-defined]
from alembic.config import Config
from src.database.connection import get_database_url

logger = logging.getLogger(__name__)


def get_alembic_config() -> Config:
    """Get Alembic configuration.

    Returns:
        Config: Alembic configuration object
    """
    # Get the project root (where alembic.ini is located)
    project_root = Path(__file__).parent.parent.parent
    alembic_ini_path = project_root / "alembic.ini"

    if not alembic_ini_path.exists():
        raise FileNotFoundError(f"alembic.ini not found at {alembic_ini_path}")

    config = Config(str(alembic_ini_path))
    # Set the script location
    config.set_main_option("script_location", str(project_root / "alembic"))
    return config


def verify_database_schema() -> bool:
    """Verify that all required tables exist in the database.

    Returns:
        bool: True if all required tables exist, False otherwise
    """
    required_tables = [
        "scrips",
        "stock_data",
        "indicators",
        "stock_profiles",
        "signal_history",
        "market_regimes",
    ]

    engine = None
    try:
        db_url = get_database_url()
        engine = create_engine(db_url)

        inspector = inspect(engine)
        existing_tables = inspector.get_table_names()

        missing_tables = set(required_tables) - set(existing_tables)

        if missing_tables:
            logger.error(f"Missing tables: {missing_tables}")
            return False

        logger.info(f"All {len(required_tables)} required tables exist")
        return True

    except Exception as e:
        logger.error(f"Error verifying database schema: {e}")
        return False
    finally:
        if engine:
            engine.dispose()


def initialize_database(upgrade: bool = True) -> bool:
    """Initialize the database schema.

    Args:
        upgrade: Whether to run migrations (default: True)

    Returns:
        bool: True if initialization successful, False otherwise
    """
    try:
        db_url = get_database_url()
        logger.info(f"Initializing database: {db_url[:30]}...")

        # Verify database connection
        engine = create_engine(db_url)
        with engine.connect() as conn:
            result = conn.execute(text("SELECT 1"))
            result.fetchone()
        logger.info("Database connection successful")
        engine.dispose()

        # Run migrations if requested
        if upgrade:
            logger.info("Running database migrations...")
            config = get_alembic_config()
            command.upgrade(config, "head")
            logger.info("Migrations completed successfully")

        # Verify schema
        if verify_database_schema():
            logger.info("Database initialization completed successfully")
            return True
        else:
            logger.error("Database schema verification failed")
            return False

    except Exception as e:
        logger.error(f"Error initializing database: {e}")
        return False


def reset_database() -> bool:
    """Reset the database by downgrading and upgrading migrations.

    WARNING: This will DELETE ALL DATA in the database!

    Returns:
        bool: True if reset successful, False otherwise
    """
    try:
        logger.warning("Resetting database - THIS WILL DELETE ALL DATA!")

        config = get_alembic_config()

        # Downgrade to base (remove all tables)
        logger.info("Downgrading to base...")
        command.downgrade(config, "base")

        # Upgrade to head (recreate all tables)
        logger.info("Upgrading to head...")
        command.upgrade(config, "head")

        # Verify schema
        if verify_database_schema():
            logger.info("Database reset completed successfully")
            return True
        else:
            logger.error("Database schema verification failed after reset")
            return False

    except Exception as e:
        logger.error(f"Error resetting database: {e}")
        return False


def main():
    """CLI entry point for database initialization."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    import argparse

    parser = argparse.ArgumentParser(description="Database initialization utility")
    parser.add_argument(
        "--verify-only",
        action="store_true",
        help="Only verify schema, don't run migrations",
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Reset database (WARNING: deletes all data)",
    )

    args = parser.parse_args()

    if args.reset:
        confirm = input("Are you sure you want to RESET the database? (yes/no): ")
        if confirm.lower() != "yes":
            print("Reset cancelled")
            sys.exit(0)

        success = reset_database()
        sys.exit(0 if success else 1)

    elif args.verify_only:
        success = verify_database_schema()
        sys.exit(0 if success else 1)

    else:
        success = initialize_database()
        sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
