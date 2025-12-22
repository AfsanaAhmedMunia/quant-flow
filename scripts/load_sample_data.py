#!/usr/bin/env python3
"""Load sample stock data from CSV into database for testing.

This script loads sample OHLCV data for GP, SQURPHARMA, and BATBC
from fixtures/sample_stock_data.csv into the database.

Usage:
    python scripts/load_sample_data.py
    python scripts/load_sample_data.py --clear  # Clear existing data first
"""

import argparse
import csv
import logging
import sys
from datetime import datetime
from decimal import Decimal
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.database.connection import get_db_session
from src.database.models import Scrip, StockData

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def clear_stock_data(session, symbols: list[str] | None = None):
    """Clear stock data for specified symbols.

    Args:
        session: Database session
        symbols: List of symbols to clear (None = clear all)
    """
    if symbols:
        for symbol in symbols:
            scrip = session.query(Scrip).filter_by(symbol=symbol).first()
            if scrip:
                count = session.query(StockData).filter_by(scrip_id=scrip.id).count()
                session.query(StockData).filter_by(scrip_id=scrip.id).delete()
                logger.info(f"Deleted {count} records for {symbol}")
    else:
        count = session.query(StockData).count()
        session.query(StockData).delete()
        logger.info(f"Deleted all {count} stock data records")

    session.commit()


def load_sample_data(session, csv_file: str = "fixtures/sample_stock_data.csv") -> dict[str, int]:
    """Load sample data from CSV file.

    Args:
        session: Database session
        csv_file: Path to CSV file

    Returns:
        Dictionary with counts per symbol
    """
    csv_path = project_root / csv_file
    if not csv_path.exists():
        logger.error(f"CSV file not found: {csv_path}")
        return {}

    logger.info(f"Loading sample data from {csv_path}...")

    counts: dict[str, int] = {}
    scrip_cache: dict[str, Scrip] = {}

    try:
        with open(csv_path, encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                symbol = row["symbol"].strip().upper()
                date_str = row["date"].strip()

                # Get or create scrip
                if symbol not in scrip_cache:
                    scrip = session.query(Scrip).filter_by(symbol=symbol).first()
                    if not scrip:
                        logger.info(f"Creating scrip for {symbol}")
                        scrip = Scrip(symbol=symbol, is_active=1)
                        session.add(scrip)
                        session.flush()  # Get the ID
                    scrip_cache[symbol] = scrip

                scrip = scrip_cache[symbol]

                # Parse date
                date = datetime.strptime(date_str, "%Y-%m-%d").date()

                # Check if data already exists
                existing = session.query(StockData).filter_by(scrip_id=scrip.id, date=date).first()
                if existing:
                    logger.debug(f"Skipping existing data: {symbol} {date}")
                    continue

                # Create stock data record
                stock_data = StockData(
                    scrip_id=scrip.id,
                    date=date,
                    open=Decimal(row["open"]),
                    high=Decimal(row["high"]),
                    low=Decimal(row["low"]),
                    close=Decimal(row["close"]),
                    volume=int(row["volume"]),
                    trades=int(row["trades"]) if row.get("trades") else None,
                    turnover=Decimal(row["turnover"]) if row.get("turnover") else None,
                )
                session.add(stock_data)

                counts[symbol] = counts.get(symbol, 0) + 1

        session.commit()
        logger.info(f"Successfully loaded sample data: {counts}")
        return counts

    except Exception as e:
        logger.error(f"Error loading sample data: {e}", exc_info=True)
        session.rollback()
        return {}


def verify_data(session):
    """Verify loaded data.

    Args:
        session: Database session
    """
    logger.info("\nVerifying loaded data...")

    # Get symbols with data
    scrips = session.query(Scrip).all()

    print(f"\n{'Symbol':<15} {'Records':<10} {'Date Range':<40}")
    print("=" * 70)

    for scrip in scrips:
        count = session.query(StockData).filter_by(scrip_id=scrip.id).count()
        if count > 0:
            min_date = (
                session.query(StockData.date)
                .filter_by(scrip_id=scrip.id)
                .order_by(StockData.date)
                .first()[0]
            )
            max_date = (
                session.query(StockData.date)
                .filter_by(scrip_id=scrip.id)
                .order_by(StockData.date.desc())
                .first()[0]
            )

            print(f"{scrip.symbol:<15} {count:<10} {min_date} to {max_date}")

    total = session.query(StockData).count()
    print(f"\nTotal stock data records: {total}")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="Load sample stock data into database")
    parser.add_argument(
        "--clear",
        action="store_true",
        help="Clear existing data for sample stocks before loading",
    )
    parser.add_argument(
        "--verify",
        action="store_true",
        help="Only verify data (don't load)",
    )
    parser.add_argument(
        "--file",
        type=str,
        default="fixtures/sample_stock_data.csv",
        help="CSV file to load (default: fixtures/sample_stock_data.csv)",
    )

    args = parser.parse_args()

    try:
        with get_db_session() as session:
            if args.verify:
                verify_data(session)
                return

            if args.clear:
                # Clear data for sample stocks only
                clear_stock_data(session, ["GP", "SQURPHARMA", "BATBC"])

            # Load sample data
            counts = load_sample_data(session, args.file)

            if counts:
                logger.info(f"Loading complete. Records loaded: {sum(counts.values())}")
                verify_data(session)
            else:
                logger.warning("No data was loaded")

    except Exception as e:
        logger.error(f"Error: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
