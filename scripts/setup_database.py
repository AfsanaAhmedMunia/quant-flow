#!/usr/bin/env python3
"""Database setup script.

This script sets up the database for quant-flow, including:
- Database creation (PostgreSQL)
- Schema migration (via Alembic)
- Verification of tables
"""

import os
import subprocess
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))  # noqa: E402

from src.database.init_db import initialize_database, verify_database_schema


def check_postgres_installed() -> bool:
    """Check if PostgreSQL is installed."""
    try:
        result = subprocess.run(
            ["psql", "--version"],
            capture_output=True,
            text=True,
        )
        return result.returncode == 0
    except FileNotFoundError:
        return False


def create_postgres_database(db_name: str, user: str = "postgres") -> bool:
    """Create PostgreSQL database if it doesn't exist.

    Args:
        db_name: Name of the database to create
        user: PostgreSQL user (default: postgres)

    Returns:
        bool: True if database was created or already exists
    """
    try:
        # Try to connect to the database
        result = subprocess.run(
            ["psql", "-U", user, "-lqt"],
            capture_output=True,
            text=True,
        )

        if db_name in result.stdout:
            print(f"✓ Database '{db_name}' already exists")
            return True

        # Create the database
        print(f"Creating database '{db_name}'...")
        result = subprocess.run(
            ["createdb", "-U", user, db_name],
            capture_output=True,
            text=True,
        )

        if result.returncode == 0:
            print(f"✓ Database '{db_name}' created successfully")
            return True
        else:
            print(f"✗ Failed to create database: {result.stderr}")
            return False

    except Exception as e:
        print(f"✗ Error creating database: {e}")
        return False


def setup_database():
    """Main database setup function."""
    print("=" * 60)
    print("Quant-Flow Database Setup")
    print("=" * 60)

    # Check if .env file exists
    env_file = project_root / ".env"
    if not env_file.exists():
        print("\n✗ .env file not found!")
        print("  Please copy .env.example to .env and configure DATABASE_URL")
        return False

    # Get database URL from environment
    from dotenv import load_dotenv

    load_dotenv(env_file)
    db_url = os.getenv("DATABASE_URL")

    if not db_url:
        print("\n✗ DATABASE_URL not set in .env file!")
        return False

    print(f"\nDatabase URL: {db_url[:30]}...")

    # Check if using PostgreSQL
    if "postgresql" in db_url:
        print("\n1. Checking PostgreSQL installation...")
        if not check_postgres_installed():
            print("✗ PostgreSQL not installed!")
            print("  Install PostgreSQL: https://www.postgresql.org/download/")
            return False
        print("✓ PostgreSQL is installed")

        # Extract database name from URL
        db_name = db_url.split("/")[-1].split("?")[0]
        if db_name:
            print(f"\n2. Setting up database '{db_name}'...")
            # Note: This requires manual database creation for now
            print(f"  Please ensure database '{db_name}' exists before continuing.")
            print(f"  You can create it with: createdb {db_name}")  # pragma: allowlist secret
            input("  Press Enter to continue once database is created...")

    elif "sqlite" in db_url:
        print("\n1. Using SQLite database")
        print("✓ No additional setup required")

    # Initialize database schema
    print("\n3. Initializing database schema...")
    if not initialize_database():
        print("✗ Database initialization failed!")
        return False

    # Verify schema
    print("\n4. Verifying database schema...")
    if not verify_database_schema():
        print("✗ Schema verification failed!")
        return False

    print("\n" + "=" * 60)
    print("✓ Database setup completed successfully!")
    print("=" * 60)
    print("\nNext steps:")
    print("  1. Run seed script: python scripts/seed_database.py")
    print("  2. Start the application: python -m src.cli.main")
    return True


if __name__ == "__main__":
    try:
        # Try to import dotenv, install if not available
        try:
            import dotenv  # noqa: F401
        except ImportError:
            print("Installing python-dotenv...")
            subprocess.run([sys.executable, "-m", "pip", "install", "python-dotenv"])

        success = setup_database()
        sys.exit(0 if success else 1)

    except KeyboardInterrupt:
        print("\n\nSetup cancelled by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n✗ Unexpected error: {e}")
        import traceback

        traceback.print_exc()
        sys.exit(1)
