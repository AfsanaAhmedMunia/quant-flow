#!/usr/bin/env python3
"""Verify GIBD integration is working correctly.

This script performs comprehensive checks to ensure:
1. Database connectivity to GIBD
2. GIBD tables are accessible (read-only)
3. Quant-Flow tables exist and are writable
4. Data is available and recent
5. All core modules import successfully
"""

import sys
from datetime import date, timedelta

from sqlalchemy import distinct, func, text

from src.database.connection import get_db_context
from src.database.models import (
    Indicator,
    MarketRegime,
    SignalHistory,
    StockProfile,
    WsDseDailyPrice,
)


def check_connectivity():
    """Test database connectivity."""
    print("=" * 60)
    print("1. DATABASE CONNECTIVITY")
    print("=" * 60)

    try:
        with get_db_context() as session:
            # Simple query to test connection
            result = session.execute(text("SELECT 1"))
            print("✅ Database connection successful")
            return True
    except Exception as e:
        print(f"❌ Database connection failed: {e}")
        return False


def check_gibd_tables():
    """Check GIBD tables are accessible and have data."""
    print("\n" + "=" * 60)
    print("2. GIBD TABLES (Read-Only)")
    print("=" * 60)

    try:
        with get_db_context() as session:
            # Check ws_dse_daily_prices
            price_count = session.query(func.count(WsDseDailyPrice.txn_scrip)).scalar()
            print(f"✅ ws_dse_daily_prices: {price_count:,} records")

            # Check unique tickers
            ticker_count = (
                session.query(func.count(distinct(WsDseDailyPrice.txn_scrip))).scalar()
            )
            print(f"✅ Unique tickers: {ticker_count}")

            # Get sample tickers
            sample_tickers = (
                session.query(distinct(WsDseDailyPrice.txn_scrip))
                .limit(5)
                .all()
            )
            ticker_list = [row[0] for row in sample_tickers]
            print(f"✅ Sample tickers: {ticker_list}")

            # Check latest date
            latest_date = (
                session.query(func.max(WsDseDailyPrice.txn_date)).scalar()
            )
            if latest_date:
                days_old = (date.today() - latest_date).days
                print(f"✅ Latest price data: {latest_date} ({days_old} days old)")
            else:
                print("⚠️  No price data found")

            # Check indicators
            indicator_count = (
                session.query(func.count(Indicator.scrip))
                .filter(Indicator.status == "CALCULATED")
                .scalar()
            )
            print(f"✅ Computed indicators: {indicator_count:,} records")

            if indicator_count > 0:
                # Sample indicator
                sample = session.query(Indicator).first()
                if sample:
                    indicator_keys = list(sample.indicators.keys())[:5]
                    print(f"✅ Sample indicator keys: {indicator_keys}")

            return True

    except Exception as e:
        print(f"❌ GIBD tables check failed: {e}")
        return False


def check_quantflow_tables():
    """Check Quant-Flow tables exist and are writable."""
    print("\n" + "=" * 60)
    print("3. QUANT-FLOW TABLES")
    print("=" * 60)

    try:
        with get_db_context() as session:
            # Check stock_profiles
            profile_count = session.query(func.count(StockProfile.id)).scalar()
            print(f"✅ stock_profiles: {profile_count} records")

            # Check signal_history
            signal_count = session.query(func.count(SignalHistory.id)).scalar()
            print(f"✅ signal_history: {signal_count} records")

            # Check market_regimes
            regime_count = session.query(func.count(MarketRegime.id)).scalar()
            print(f"✅ market_regimes: {regime_count} records")

            # Test write capability (create and delete test profile)
            test_profile = StockProfile(
                ticker="TEST_VERIFY",
                rsi_overbought=70.0,
                rsi_oversold=30.0,
            )
            session.add(test_profile)
            session.commit()

            # Delete test profile
            session.delete(test_profile)
            session.commit()

            print("✅ Write capability verified (test record created and deleted)")

            return True

    except Exception as e:
        print(f"❌ Quant-Flow tables check failed: {e}")
        return False


def check_data_freshness():
    """Check data freshness and coverage."""
    print("\n" + "=" * 60)
    print("4. DATA FRESHNESS & COVERAGE")
    print("=" * 60)

    try:
        with get_db_context() as session:
            # Latest trading date
            latest_date = (
                session.query(func.max(WsDseDailyPrice.txn_date)).scalar()
            )

            if not latest_date:
                print("❌ No trading data found")
                return False

            days_old = (date.today() - latest_date).days

            if days_old <= 1:
                print(f"✅ Data is current: {latest_date} ({days_old} days old)")
            elif days_old <= 3:
                print(f"⚠️  Data is {days_old} days old: {latest_date}")
            else:
                print(f"❌ Data is stale: {latest_date} ({days_old} days old)")

            # Tickers with data on latest date
            ticker_count = (
                session.query(func.count(distinct(WsDseDailyPrice.txn_scrip)))
                .filter(WsDseDailyPrice.txn_date == latest_date)
                .scalar()
            )
            print(f"✅ Tickers with latest data: {ticker_count}")

            # Indicators computed for latest date
            indicators_computed = (
                session.query(func.count(Indicator.scrip))
                .filter(
                    Indicator.trading_date == latest_date,
                    Indicator.status == "CALCULATED",
                )
                .scalar()
            )
            print(f"✅ Indicators computed: {indicators_computed}/{ticker_count}")

            if indicators_computed < ticker_count:
                missing = ticker_count - indicators_computed
                print(f"⚠️  Missing indicators for {missing} tickers")

            # Check last 7 days coverage
            cutoff_date = latest_date - timedelta(days=7)

            price_records = (
                session.query(WsDseDailyPrice.txn_scrip, WsDseDailyPrice.txn_date)
                .filter(WsDseDailyPrice.txn_date >= cutoff_date)
                .count()
            )

            indicator_records = (
                session.query(Indicator.scrip, Indicator.trading_date)
                .filter(
                    Indicator.trading_date >= cutoff_date,
                    Indicator.status == "CALCULATED",
                )
                .count()
            )

            coverage_pct = (
                (indicator_records / price_records * 100) if price_records > 0 else 0
            )
            print(f"✅ Last 7 days coverage: {coverage_pct:.1f}% ({indicator_records}/{price_records})")

            return days_old <= 3

    except Exception as e:
        print(f"❌ Data freshness check failed: {e}")
        return False


def check_imports():
    """Check all core modules import successfully."""
    print("\n" + "=" * 60)
    print("5. MODULE IMPORTS")
    print("=" * 60)

    modules_to_check = [
        ("src.database.models", "Database models"),
        ("src.database.gibd_indicator_reader", "GIBD indicator reader"),
        ("src.fast_track.indicator_pipeline", "Indicator pipeline"),
        ("src.fast_track.signal_engine", "Signal engine"),
        ("src.profiling.calibrator", "Stock calibrator"),
        ("src.backtesting.outcome_tracker", "Outcome tracker"),
        ("src.backtesting.analyzer", "Backtest analyzer"),
        ("src.sectors.manager", "Sector manager"),
        ("src.api.routes", "API routes"),
        ("src.tasks.celery_tasks", "Celery tasks"),
        ("src.tasks.gibd_sync", "GIBD sync tasks"),
        ("src.tasks.exit_checker", "Exit signal checker"),
    ]

    all_success = True

    for module_name, description in modules_to_check:
        try:
            __import__(module_name)
            print(f"✅ {description:30s} ({module_name})")
        except Exception as e:
            print(f"❌ {description:30s} ({module_name})")
            print(f"   Error: {str(e)[:80]}")
            all_success = False

    return all_success


def check_cli():
    """Check CLI is functional."""
    print("\n" + "=" * 60)
    print("6. CLI FUNCTIONALITY")
    print("=" * 60)

    try:
        # Test CLI analyze command
        from src.cli.main import app
        from click.testing import CliRunner

        runner = CliRunner()
        result = runner.invoke(app, ["analyze", "GP"])

        if result.exit_code == 0:
            print("✅ CLI analyze command works")
        else:
            print(f"❌ CLI analyze command failed: {result.output}")
            return False

        # Test batch command with sample tickers
        result = runner.invoke(app, ["batch", "--tickers", "GP,SQURPHARMA"])

        if result.exit_code == 0:
            print("✅ CLI batch command works")
        else:
            print(f"⚠️  CLI batch command had issues: {result.output[:100]}")

        return True

    except Exception as e:
        print(f"❌ CLI check failed: {e}")
        return False


def main():
    """Run all verification checks."""
    print("\n" + "=" * 60)
    print("GIBD INTEGRATION VERIFICATION")
    print("=" * 60)
    print()

    results = {
        "connectivity": check_connectivity(),
        "gibd_tables": check_gibd_tables(),
        "quantflow_tables": check_quantflow_tables(),
        "data_freshness": check_data_freshness(),
        "imports": check_imports(),
        "cli": check_cli(),
    }

    # Summary
    print("\n" + "=" * 60)
    print("VERIFICATION SUMMARY")
    print("=" * 60)

    passed = sum(1 for v in results.values() if v)
    total = len(results)

    for check_name, success in results.items():
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status:10s} {check_name.replace('_', ' ').title()}")

    print()
    print(f"Results: {passed}/{total} checks passed")

    if passed == total:
        print("\n🎉 GIBD Integration Verified Successfully!")
        print("✅ System is production ready")
        return 0
    else:
        print("\n⚠️  Some checks failed - review output above")
        return 1


if __name__ == "__main__":
    sys.exit(main())
