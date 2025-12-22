#!/usr/bin/env python3
"""Database seeding script for DSE (Dhaka Stock Exchange) stocks.

This script populates the scrips table with DSE ticker symbols.

Usage:
    python scripts/seed_database.py                    # Seed all stocks
    python scripts/seed_database.py --clear            # Clear existing + seed
    python scripts/seed_database.py --ticker GP        # Add single ticker
    python scripts/seed_database.py --file stocks.csv  # Load from CSV
"""

import argparse
import csv
import logging
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.database.connection import get_db_session
from src.database.models import Scrip

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


# DSE Stock List - Common stocks from Dhaka Stock Exchange
# Format: (symbol, name, sector)
DSE_STOCKS = [
    # Banking
    ("GP", "Grameenphone Ltd", "Telecommunication"),
    ("SQURPHARMA", "Square Pharmaceuticals Ltd", "Pharmaceuticals"),
    ("BATBC", "British American Tobacco Bangladesh", "Food & Allied"),
    ("BRACBANK", "BRAC Bank Limited", "Bank"),
    ("EBL", "Eastern Bank Limited", "Bank"),
    ("CITYBANK", "The City Bank Limited", "Bank"),
    ("DUTCHBANGLABANK", "Dutch-Bangla Bank Limited", "Bank"),
    ("ISLAMIBANK", "Islami Bank Bangladesh Limited", "Bank"),
    ("MTBL", "Mutual Trust Bank Limited", "Bank"),
    ("NCCBANK", "NCC Bank Limited", "Bank"),
    ("ONEBANKLTD", "One Bank Limited", "Bank"),
    ("PRIMEBANK", "Prime Bank Limited", "Bank"),
    ("PUBALIBANK", "Pubali Bank Limited", "Bank"),
    ("SOUTHEASTBANK", "Southeast Bank Limited", "Bank"),
    ("TRUSTBANK", "Trust Bank Limited", "Bank"),
    ("UTTARABANK", "Uttara Bank Limited", "Bank"),
    # Pharmaceuticals & Chemicals
    ("BEXIMCO", "Beximco Pharmaceuticals Ltd", "Pharmaceuticals"),
    ("ACI", "ACI Limited", "Pharmaceuticals"),
    ("RENATA", "Renata Limited", "Pharmaceuticals"),
    ("IBN SINA", "IBN SINA Pharmaceutical Industry Ltd", "Pharmaceuticals"),
    ("ORIONPHARM", "Orion Pharma Limited", "Pharmaceuticals"),
    ("ACIFORMEN", "ACI Formulations Limited", "Pharmaceuticals"),
    # Telecommunication
    ("ROBI", "Robi Axiata Limited", "Telecommunication"),
    # Food & Allied
    ("OLYMPIC", "Olympic Industries Limited", "Food & Allied"),
    ("RENWICKJAI", "Renwick Jajneswar & Co. Limited", "Food & Allied"),
    ("ABBANK", "AB Bank Limited", "Bank"),
    # Fuel & Power
    ("SUMITPOWER", "Summit Power Limited", "Fuel & Power"),
    ("GENEXIL", "Generation Next Fashions Limited", "Textile"),
    # Engineering
    ("SINGERBD", "Singer Bangladesh Limited", "Engineering"),
    ("WALTONHIL", "Walton Hi-Tech Industries Limited", "Engineering"),
    # Cement
    ("HEIDELBERGCEM", "Heidelberg Cement Bangladesh Limited", "Cement"),
    ("CONFIDCEM", "Confidence Cement Limited", "Cement"),
    ("MICEMENT", "MI Cement Factory Limited", "Cement"),
    # Textile
    ("BXPHARMA", "Beximco Pharmaceuticals Ltd", "Pharmaceuticals"),
    ("MARICO", "Marico Bangladesh Limited", "Food & Allied"),
    # Financial Institutions
    ("IDLC", "IDLC Finance Limited", "Financial Institutions"),
    ("LANKABAFIN", "LankaBangla Finance Limited", "Financial Institutions"),
    ("PLFSL", "Prime Finance & Investment Limited", "Financial Institutions"),
    ("UNIONCAP", "Union Capital Limited", "Financial Institutions"),
    # Insurance
    ("DELTALIFE", "Delta Life Insurance Company Limited", "Insurance"),
    ("POPULARLIF", "Popular Life Insurance Company Limited", "Insurance"),
    ("PRAGATIINS", "Pragati Insurance Limited", "Insurance"),
    ("PRIMEINSU", "Prime Islami Life Insurance Limited", "Insurance"),
    # IT & Services
    ("AAMRATECH", "Aamra Technologies Limited", "IT-Sector"),
    ("BDCOM", "BDCOM Online Limited", "IT-Sector"),
    # Mutual Funds
    ("ICB3RDNRB", "ICB AMCL Third NRB Mutual Fund", "Mutual Funds"),
    ("ICBAGRANI1", "ICB AMCL Agrani Bank Balanced Fund", "Mutual Funds"),
    ("ICBEPMF1S1", "ICB AMCL EBL Mutual Fund", "Mutual Funds"),
    # Miscellaneous
    ("OIMEX", "Oimex Electrode Limited", "Engineering"),
    ("PENINSULA", "Peninsula Chittagong Limited", "Tannery Industries"),
    ("RAKCERAMIC", "RAK Ceramics (Bangladesh) Limited", "Ceramics Sector"),
    # Additional popular stocks
    ("BEACONPHAR", "Beacon Pharmaceuticals Limited", "Pharmaceuticals"),
    ("BSRMSTEEL", "BSRM Steels Limited", "Engineering"),
    ("DESHBANDHU", "Deshbandhu Polymer Limited", "Engineering"),
    ("FEKDIL", "FE Khan Digital Limited", "IT-Sector"),
    ("GHAIL", "GlaxoSmithKline (GSK) Bangladesh Limited", "Pharmaceuticals"),
    ("HEIDELBCEM", "Heidelberg Cement Bangladesh Limited", "Cement"),
    ("ISLAMICFIN", "Islamic Finance and Investment Limited", "Financial Institutions"),
    ("JAMUNAOIL", "Jamuna Oil Company Limited", "Fuel & Power"),
    ("KEYACOSMET", "Keya Cosmetics Limited", "Pharmaceuticals"),
    ("LINDEBD", "Linde Bangladesh Limited", "Engineering"),
    ("MEGHNACEM", "Meghna Cement Mills Limited", "Cement"),
    ("NAVANAPHAR", "Navana Pharmaceuticals Limited", "Pharmaceuticals"),
    ("PARAMOUNT", "Paramount Textile Limited", "Textile"),
    ("PHARMAID", "Pharma Aids Limited", "Pharmaceuticals"),
    ("RNSPIN", "RN Spinning Mills Limited", "Textile"),
    ("SHAHJALAL", "Shahjalal Islami Bank Limited", "Bank"),
    ("THAISAUDI", "Thai-Bangla Synthetics Limited", "Textile"),
    ("UNILEVER", "Unilever Consumer Care Limited", "Food & Allied"),
    ("ZAHEENSPIN", "Zaheen Spinning Mills Limited", "Textile"),
]


def clear_scrips(session):
    """Clear all existing scrips from database.

    Args:
        session: Database session
    """
    logger.warning("Clearing all existing scrips...")
    count = session.query(Scrip).count()
    session.query(Scrip).delete()
    session.commit()
    logger.info(f"Deleted {count} existing scrips")


def load_from_csv(csv_file: str, session) -> int:
    """Load scrips from CSV file.

    Expected CSV format:
        symbol,name,sector
        GP,Grameenphone Ltd,Telecommunication

    Args:
        csv_file: Path to CSV file
        session: Database session

    Returns:
        Number of scrips loaded
    """
    logger.info(f"Loading scrips from {csv_file}...")
    loaded = 0

    try:
        with open(csv_file, encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                symbol = row.get("symbol", "").strip().upper()
                name = row.get("name", "").strip()
                sector = row.get("sector", "").strip()

                if not symbol:
                    logger.warning(f"Skipping row with empty symbol: {row}")
                    continue

                # Check if already exists
                existing = session.query(Scrip).filter_by(symbol=symbol).first()
                if existing:
                    logger.debug(f"Scrip {symbol} already exists, skipping")
                    continue

                scrip = Scrip(symbol=symbol, name=name or None, sector=sector or None, is_active=1)
                session.add(scrip)
                loaded += 1

        session.commit()
        logger.info(f"Loaded {loaded} scrips from CSV")
        return loaded

    except FileNotFoundError:
        logger.error(f"CSV file not found: {csv_file}")
        return 0
    except Exception as e:
        logger.error(f"Error loading from CSV: {e}")
        session.rollback()
        return 0


def seed_dse_stocks(session) -> int:
    """Seed DSE stocks into database.

    Args:
        session: Database session

    Returns:
        Number of scrips added
    """
    logger.info(f"Seeding {len(DSE_STOCKS)} DSE stocks...")
    added = 0

    for symbol, name, sector in DSE_STOCKS:
        # Check if already exists
        existing = session.query(Scrip).filter_by(symbol=symbol).first()
        if existing:
            logger.debug(f"Scrip {symbol} already exists, updating...")
            existing.name = name
            existing.sector = sector
            existing.is_active = 1
        else:
            scrip = Scrip(symbol=symbol, name=name, sector=sector, is_active=1)
            session.add(scrip)
            added += 1

    session.commit()
    logger.info(f"Added {added} new scrips, total DSE stocks in database: {len(DSE_STOCKS)}")
    return added


def add_single_ticker(symbol: str, name: str | None, sector: str | None, session) -> bool:
    """Add a single ticker to database.

    Args:
        symbol: Stock ticker symbol
        name: Company name (optional)
        sector: Sector (optional)
        session: Database session

    Returns:
        True if added, False if already exists
    """
    symbol = symbol.upper().strip()

    existing = session.query(Scrip).filter_by(symbol=symbol).first()
    if existing:
        logger.info(f"Ticker {symbol} already exists")
        return False

    scrip = Scrip(symbol=symbol, name=name, sector=sector, is_active=1)
    session.add(scrip)
    session.commit()
    logger.info(f"Added ticker: {symbol}")
    return True


def list_scrips(session, limit: int = 10):
    """List scrips in database.

    Args:
        session: Database session
        limit: Maximum number to display (0 for all)
    """
    query = session.query(Scrip).filter_by(is_active=1).order_by(Scrip.symbol)

    scrips = query.limit(limit).all() if limit > 0 else query.all()

    total = session.query(Scrip).filter_by(is_active=1).count()

    print(f"\n{'Symbol':<20} {'Name':<50} {'Sector':<30}")
    print("=" * 100)
    for scrip in scrips:
        print(f"{scrip.symbol:<20} {scrip.name or 'N/A':<50} {scrip.sector or 'N/A':<30}")

    if limit > 0 and total > limit:
        print(f"\n... showing {limit} of {total} total active scrips")
    else:
        print(f"\nTotal active scrips: {total}")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="Seed database with DSE stock symbols")
    parser.add_argument("--clear", action="store_true", help="Clear existing scrips before seeding")
    parser.add_argument("--ticker", type=str, help="Add a single ticker symbol")
    parser.add_argument("--name", type=str, help="Company name (use with --ticker)")
    parser.add_argument("--sector", type=str, help="Sector (use with --ticker)")
    parser.add_argument("--file", type=str, help="Load scrips from CSV file")
    parser.add_argument("--list", action="store_true", help="List all scrips in database")
    parser.add_argument("--limit", type=int, default=10, help="Limit for --list (0 for all)")

    args = parser.parse_args()

    try:
        with get_db_session() as session:
            if args.list:
                list_scrips(session, args.limit)
                return

            if args.clear:
                clear_scrips(session)

            if args.file:
                loaded = load_from_csv(args.file, session)
                logger.info(f"CSV loading complete: {loaded} scrips loaded")
            elif args.ticker:
                add_single_ticker(args.ticker, args.name, args.sector, session)
            else:
                # Default: seed all DSE stocks
                added = seed_dse_stocks(session)
                logger.info(f"Seeding complete: {added} new scrips added")

            # Show summary
            total = session.query(Scrip).filter_by(is_active=1).count()
            logger.info(f"Total active scrips in database: {total}")

    except Exception as e:
        logger.error(f"Error during seeding: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
