#!/usr/bin/env python
"""Batch calibration script for all DSE stocks.

This script calibrates all stocks in the database, determining stock-specific
RSI thresholds, volume characteristics, volatility categories, and support/
resistance levels.

Usage:
    python scripts/calibrate_all_stocks.py --all
    python scripts/calibrate_all_stocks.py --updated-only
    python scripts/calibrate_all_stocks.py --tickers GP,SQURPHARMA

Features:
- Progress tracking and logging
- Error handling (continue on individual failures)
- Summary report at end
- Support for selective calibration
"""

import argparse
import logging
import sys
from datetime import datetime
from typing import Optional

from sqlalchemy.orm import Session

from src.database.connection import get_db_context
from src.database.models import Scrip, StockProfile
from src.profiling.calibrator import StockCalibrator

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[logging.StreamHandler(sys.stdout), logging.FileHandler("calibration.log")],
)

logger = logging.getLogger(__name__)


class CalibrationStats:
    """Track calibration statistics."""

    def __init__(self):
        self.total = 0
        self.successful = 0
        self.failed = 0
        self.skipped = 0
        self.failed_tickers = []
        self.start_time = None
        self.end_time = None

    def start(self):
        """Mark calibration start."""
        self.start_time = datetime.now()

    def finish(self):
        """Mark calibration finish."""
        self.end_time = datetime.now()

    def add_success(self):
        """Record successful calibration."""
        self.successful += 1

    def add_failure(self, ticker: str):
        """Record failed calibration."""
        self.failed += 1
        self.failed_tickers.append(ticker)

    def add_skip(self):
        """Record skipped calibration."""
        self.skipped += 1

    @property
    def duration(self) -> str:
        """Get calibration duration."""
        if self.start_time and self.end_time:
            delta = self.end_time - self.start_time
            return str(delta).split(".")[0]  # Remove microseconds
        return "N/A"

    @property
    def success_rate(self) -> float:
        """Calculate success rate percentage."""
        if self.total == 0:
            return 0.0
        return (self.successful / self.total) * 100

    def print_summary(self):
        """Print calibration summary."""
        print("\n" + "=" * 70)
        print("CALIBRATION SUMMARY")
        print("=" * 70)
        print(f"Total stocks processed: {self.total}")
        print(f"Successful: {self.successful}")
        print(f"Failed: {self.failed}")
        print(f"Skipped: {self.skipped}")
        print(f"Success rate: {self.success_rate:.1f}%")
        print(f"Duration: {self.duration}")

        if self.failed_tickers:
            print(f"\nFailed tickers ({len(self.failed_tickers)}):")
            for ticker in self.failed_tickers:
                print(f"  - {ticker}")

        print("=" * 70)


def get_tickers_to_calibrate(
    session: Session,
    all_stocks: bool = False,
    updated_only: bool = False,
    ticker_list: Optional[list[str]] = None,
) -> list[str]:
    """Get list of tickers to calibrate.

    Args:
        session: Database session
        all_stocks: Calibrate all active stocks
        updated_only: Only calibrate stocks with recent data updates
        ticker_list: Specific list of ticker symbols

    Returns:
        List of ticker symbols to calibrate
    """
    if ticker_list:
        # Validate tickers exist
        tickers = []
        for ticker in ticker_list:
            scrip = session.query(Scrip).filter_by(symbol=ticker).first()
            if scrip:
                tickers.append(ticker)
            else:
                logger.warning(f"Ticker {ticker} not found in database")
        return tickers

    elif all_stocks:
        # Get all active stocks
        scrips = session.query(Scrip).filter_by(is_active=1).all()
        return [scrip.symbol for scrip in scrips]

    elif updated_only:
        # Get stocks that need recalibration
        # (no profile or calibrated more than 30 days ago)
        from datetime import timedelta

        cutoff_date = datetime.utcnow() - timedelta(days=30)

        scrips = (
            session.query(Scrip)
            .outerjoin(StockProfile)
            .filter(Scrip.is_active == 1)
            .filter(
                (StockProfile.id == None)
                | (StockProfile.last_calibrated_at == None)  # noqa: E711
                | (StockProfile.last_calibrated_at < cutoff_date)  # noqa: E711
            )
            .all()
        )

        return [scrip.symbol for scrip in scrips]

    else:
        return []


def calibrate_stocks(tickers: list[str], session: Session, stats: CalibrationStats):
    """Calibrate list of stocks.

    Args:
        tickers: List of ticker symbols
        session: Database session
        stats: Statistics tracker
    """
    calibrator = StockCalibrator()

    stats.total = len(tickers)

    logger.info(f"Starting calibration for {stats.total} stocks")
    print(f"\nCalibrating {stats.total} stocks...")
    print("-" * 70)

    for i, ticker in enumerate(tickers, 1):
        # Progress indicator
        progress = (i / stats.total) * 100
        print(f"[{i}/{stats.total}] ({progress:.1f}%) {ticker}...", end=" ")

        try:
            profile = calibrator.calibrate_stock(ticker, session=session)

            if profile:
                stats.add_success()
                print(f"✓ Success (RSI: {profile.rsi_oversold:.1f}/{profile.rsi_overbought:.1f})")
            else:
                stats.add_skip()
                print("⚠ Skipped (insufficient data)")

        except Exception as e:
            stats.add_failure(ticker)
            print(f"✗ Failed: {e}")
            logger.error(f"Failed to calibrate {ticker}: {e}")

    print("-" * 70)


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="Batch calibration for DSE stocks")

    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--all", action="store_true", help="Calibrate all active stocks")
    group.add_argument(
        "--updated-only",
        action="store_true",
        help="Calibrate only stocks needing updates (no profile or >30 days old)",
    )
    group.add_argument(
        "--tickers", type=str, help="Comma-separated list of specific tickers (e.g., GP,SQURPHARMA)"
    )

    args = parser.parse_args()

    # Parse ticker list if provided
    ticker_list = None
    if args.tickers:
        ticker_list = [t.strip().upper() for t in args.tickers.split(",")]

    # Initialize stats
    stats = CalibrationStats()
    stats.start()

    try:
        with get_db_context() as session:
            # Get tickers to calibrate
            tickers = get_tickers_to_calibrate(
                session,
                all_stocks=args.all,
                updated_only=args.updated_only,
                ticker_list=ticker_list,
            )

            if not tickers:
                print("No stocks to calibrate.")
                return 0

            # Calibrate stocks
            calibrate_stocks(tickers, session, stats)

    except Exception as e:
        logger.error(f"Calibration batch failed: {e}")
        print(f"\nERROR: {e}")
        return 1

    finally:
        stats.finish()
        stats.print_summary()

    # Exit with success if >95% success rate
    if stats.success_rate >= 95.0:
        logger.info("Calibration completed successfully")
        return 0
    else:
        logger.warning(f"Calibration completed with low success rate: {stats.success_rate:.1f}%")
        return 1


if __name__ == "__main__":
    sys.exit(main())
