# GIBD Database Integration - Migration Guide

**Date**: December 22, 2025
**Status**: Complete ✅
**Target**: Consolidate Quant-Flow to use GIBD database exclusively

---

## Table of Contents

1. [Overview](#overview)
2. [Breaking Changes](#breaking-changes)
3. [Migration Steps](#migration-steps)
4. [Code Changes](#code-changes)
5. [Verification](#verification)
6. [Rollback Procedure](#rollback-procedure)
7. [Troubleshooting](#troubleshooting)

---

## Overview

### What Changed

Quant-Flow has been consolidated to use **only** the GIBD database (`ws_gibd_dse_daily_trades`), eliminating the separate `gibd_quant` database. This integration provides:

- Single source of truth for stock data
- No data synchronization issues
- Direct access to GIBD's computed indicators
- Reduced infrastructure complexity

### Architecture Before vs After

**Before (Separate Databases):**
```
quant-flow → gibd_quant database
                ├── scrips (ticker master)
                ├── stock_data (OHLCV)
                ├── indicators
                └── ...

GIBD system → gibd_dev database
                ├── ws_dse_daily_prices
                └── indicators
```

**After (Consolidated):**
```
quant-flow → ws_gibd_dse_daily_trades (shared with GIBD)
GIBD system → ws_gibd_dse_daily_trades (shared with Quant-Flow)

    SHARED DATABASE:
    ├── ws_dse_daily_prices (GIBD managed, Quant-Flow reads)
    ├── indicators (GIBD managed, Quant-Flow reads)
    ├── stock_profiles (Quant-Flow managed)
    ├── signal_history (Quant-Flow managed)
    └── market_regimes (Quant-Flow managed)
```

---

## Breaking Changes

### Database Schema

**Removed Tables:**
- ❌ `scrips` - No longer needed (query distinct tickers from ws_dse_daily_prices)
- ❌ `stock_data` - Replaced by GIBD's ws_dse_daily_prices

**Removed ORM Models:**
- ❌ `Scrip` class
- ❌ `StockData` class

**Modified Tables:**
- ✅ `stock_profiles`: Changed `scrip_id` (INTEGER FK) → `ticker` (TEXT)
- ✅ `signal_history`: Changed `scrip_id` (INTEGER FK) → `ticker` (TEXT)
- ✅ `market_regimes`: Renamed `metadata` → `extra_metadata` (SQLAlchemy reserved word)

### API Changes

**Old Code (No Longer Works):**
```python
from src.database.models import Scrip, StockData

# Get scrip by symbol
scrip = session.query(Scrip).filter_by(symbol='GP').first()

# Get stock data
stock_data = session.query(StockData).filter(
    StockData.scrip_id == scrip.id
).all()
```

**New Code (GIBD Integrated):**
```python
from src.database.models import WsDseDailyPrice

# Get stock data directly from GIBD
stock_data = session.query(WsDseDailyPrice).filter(
    WsDseDailyPrice.txn_scrip == 'GP'
).all()
```

### Data Access Patterns

| Old Pattern | New Pattern |
|------------|-------------|
| `Scrip.symbol` | Use ticker string directly |
| `StockData.scrip_id` | `WsDseDailyPrice.txn_scrip` |
| `StockData.date` | `WsDseDailyPrice.txn_date` |
| `StockData.close` | `WsDseDailyPrice.txn_close` |
| `Indicator.scrip_id` | `Indicator.scrip` (ticker string) |
| `Indicator.indicator_name` | Access JSONB: `Indicator.indicators["RSI_14"]` |

---

## Migration Steps

### Prerequisites

1. **Backup Current Database** (if applicable):
   ```bash
   pg_dump gibd_quant > backup_gibd_quant_$(date +%Y%m%d).sql
   ```

2. **Verify GIBD Access**:
   ```bash
   psql -U ws_gibd -h 10.0.0.80 -d ws_gibd_dse_daily_trades -c "SELECT COUNT(*) FROM ws_dse_daily_prices;"
   ```

3. **Pull Latest Code**:
   ```bash
   git pull origin main
   git checkout main
   ```

### Step 1: Update Environment Configuration

**Update `.env` file:**
```bash
# OLD
DATABASE_URL=postgresql://postgres@localhost:5432/gibd_quant

# NEW
DATABASE_URL=postgresql://ws_gibd:your_password@10.0.0.80:5432/ws_gibd_dse_daily_trades
DATABASE_POOL_SIZE=5  # Reduced from 10 (shared database)
```

### Step 2: Run Database Migrations

```bash
# View current migration status
alembic current

# Upgrade to latest
alembic upgrade head
```

**Expected Output:**
```
INFO  [alembic.runtime.migration] Running upgrade  -> 0001_create_indicators_table
INFO  [alembic.runtime.migration] Running upgrade 0001_create_indicators_table -> df302a87f0c5, Add Quant-Flow tables to GIBD database
```

### Step 3: Verify Database Schema

```bash
psql -U ws_gibd -h 10.0.0.80 -d ws_gibd_dse_daily_trades
```

```sql
-- Check all tables exist
\dt

-- Verify Quant-Flow tables
SELECT COUNT(*) FROM stock_profiles;  -- Should be 0 initially
SELECT COUNT(*) FROM signal_history;  -- Should be 0 initially
SELECT COUNT(*) FROM market_regimes;  -- Should be 0 initially

-- Verify GIBD data access
SELECT COUNT(*) FROM ws_dse_daily_prices;  -- Should show ~1M+ records
SELECT COUNT(*) FROM indicators WHERE status = 'CALCULATED';  -- Should show computed indicators
```

### Step 4: Test Application

```bash
# Test database connectivity
python -c "
from src.database.connection import get_db_context
from src.database.models import WsDseDailyPrice
with get_db_context() as session:
    count = session.query(WsDseDailyPrice).count()
    print(f'✅ Connected to GIBD: {count:,} price records')
"

# Test CLI
python -m src.cli.main analyze GP

# Test batch processing
python -m src.cli.main batch --tickers GP,SQURPHARMA --output test_results.json
```

### Step 5: Update Dependencies (if needed)

```bash
# Install any missing dependencies
pip install -r requirements.txt

# Or if using poetry
poetry install
```

---

## Code Changes

### Files Modified (Core Components)

1. **src/database/models.py**
   - Removed: `Scrip`, `StockData` classes
   - Added: `WsDseDailyPrice` (read-only GIBD table)
   - Updated: `StockProfile.ticker`, `SignalHistory.ticker`

2. **src/fast_track/indicator_pipeline.py**
   - `_query_stock_data()`: Query `WsDseDailyPrice`
   - `_query_cached_indicators()`: Read GIBD JSONB indicators
   - `_write_cached_indicators()`: Made no-op (GIBD manages indicators)

3. **src/fast_track/signal_engine.py**
   - Removed all `Scrip` lookups
   - Query `WsDseDailyPrice` directly with ticker
   - Read indicators from GIBD JSONB structure

4. **src/profiling/calibrator.py**
   - Query `WsDseDailyPrice.txn_scrip` directly
   - Create `StockProfile` with ticker instead of scrip_id

5. **src/backtesting/outcome_tracker.py**
   - Create `SignalHistory` with ticker directly
   - Query `WsDseDailyPrice.txn_scrip` for outcomes

6. **src/cli/main.py**
   - `batch --all`: Query distinct tickers from GIBD

7. **src/sectors/manager.py**
   - Query `WsDseDailyPrice` for sector performance
   - Use `txn_close`, `txn_high`, `txn_low` columns

8. **src/api/routes.py**
   - Use `signal.ticker` instead of scrip lookups

9. **src/tasks/celery_tasks.py**
   - Query distinct tickers from GIBD for batch processing

10. **src/tasks/exit_checker.py**
    - Use `WsDseDailyPrice` with JSONB indicator extraction

### New Files Created

1. **src/database/gibd_indicator_reader.py**
   - Service for reading GIBD indicators
   - Methods: `get_indicators()`, `get_indicators_batch()`, `get_coverage_stats()`

2. **src/tasks/gibd_sync.py**
   - Celery tasks for GIBD data monitoring
   - Tasks: `verify_data_freshness()`, `check_missing_indicators()`, `daily_health_check()`

### Migration Code Examples

**Example 1: Getting Stock Data**
```python
# OLD
from src.database.models import Scrip, StockData

scrip = session.query(Scrip).filter_by(symbol='GP').first()
data = session.query(StockData).filter(StockData.scrip_id == scrip.id).all()

# NEW
from src.database.models import WsDseDailyPrice

data = session.query(WsDseDailyPrice).filter(
    WsDseDailyPrice.txn_scrip == 'GP'
).all()
```

**Example 2: Getting Indicators**
```python
# OLD
indicators = session.query(Indicator).filter(
    Indicator.scrip_id == scrip_id,
    Indicator.indicator_name == 'RSI_14'
).first()
rsi_value = indicators.value

# NEW
from src.database.gibd_indicator_reader import GIBDIndicatorReader

reader = GIBDIndicatorReader(session)
indicators = reader.get_indicators('GP', date(2025, 12, 22))
rsi_value = indicators.get('RSI_14')  # Direct JSONB access
```

**Example 3: Creating Stock Profile**
```python
# OLD
profile = StockProfile(
    scrip_id=scrip.id,
    rsi_overbought=70.0
)

# NEW
profile = StockProfile(
    ticker='GP',
    rsi_overbought=70.0
)
```

---

## Verification

### Automated Verification Script

Create `scripts/verify_gibd_integration.py`:
```python
"""Verify GIBD integration is working correctly."""

from datetime import date
from sqlalchemy import distinct, func

from src.database.connection import get_db_context
from src.database.models import (
    WsDseDailyPrice,
    Indicator,
    StockProfile,
    SignalHistory,
    MarketRegime,
)

def verify_integration():
    with get_db_context() as session:
        # Check GIBD tables
        price_count = session.query(func.count(WsDseDailyPrice.txn_scrip)).scalar()
        print(f"✅ ws_dse_daily_prices: {price_count:,} records")

        ticker_count = session.query(func.count(distinct(WsDseDailyPrice.txn_scrip))).scalar()
        print(f"✅ Unique tickers: {ticker_count}")

        indicator_count = session.query(func.count(Indicator.scrip)).filter(
            Indicator.status == 'CALCULATED'
        ).scalar()
        print(f"✅ Computed indicators: {indicator_count:,} records")

        # Check Quant-Flow tables
        profile_count = session.query(func.count(StockProfile.id)).scalar()
        signal_count = session.query(func.count(SignalHistory.id)).scalar()
        regime_count = session.query(func.count(MarketRegime.id)).scalar()

        print(f"✅ stock_profiles: {profile_count} records")
        print(f"✅ signal_history: {signal_count} records")
        print(f"✅ market_regimes: {regime_count} records")

        print("\n✅ GIBD Integration Verified Successfully!")

if __name__ == "__main__":
    verify_integration()
```

Run verification:
```bash
python scripts/verify_gibd_integration.py
```

### Manual Verification Checklist

- [ ] Database connection successful
- [ ] GIBD tables accessible (ws_dse_daily_prices, indicators)
- [ ] Quant-Flow tables created (stock_profiles, signal_history, market_regimes)
- [ ] CLI commands work (`quant-flow analyze GP`)
- [ ] Batch processing works
- [ ] All core modules import successfully
- [ ] No Scrip/StockData references remain

---

## Rollback Procedure

### Emergency Rollback

If critical issues arise, rollback to previous version:

```bash
# 1. Git revert
git log --oneline  # Find commit hash before GIBD integration
git revert <commit-hash>

# 2. Rollback database migrations
alembic downgrade -1

# 3. Restore .env
cp .env.backup .env

# 4. Restart services
systemctl restart quant-flow-api
systemctl restart quant-flow-celery-worker
```

### Partial Rollback

If only specific issues need fixing:

```bash
# Rollback specific migration
alembic downgrade df302a87f0c5

# Cherry-pick specific fixes
git cherry-pick <fix-commit-hash>

# Re-run migration
alembic upgrade head
```

---

## Troubleshooting

### Issue: "cannot import name 'Scrip'"

**Cause**: Code still references removed Scrip model
**Fix**: Update import to use WsDseDailyPrice

```python
# OLD
from src.database.models import Scrip, StockData

# NEW
from src.database.models import WsDseDailyPrice
```

### Issue: "column 'metadata' does not exist"

**Cause**: SQLAlchemy reserved keyword conflict
**Fix**: Already renamed to `extra_metadata` in migration

### Issue: "No module named 'Scrip'"

**Cause**: Old migration files or cached imports
**Fix**:
```bash
# Clear Python cache
find . -type d -name "__pycache__" -exec rm -rf {} +
find . -name "*.pyc" -delete

# Restart Python interpreter
```

### Issue: Connection pool exhausted

**Cause**: DATABASE_POOL_SIZE too low for shared database
**Fix**: Adjust in .env
```bash
DATABASE_POOL_SIZE=5
DATABASE_MAX_OVERFLOW=10
```

### Issue: Missing indicators in GIBD

**Cause**: GIBD hasn't computed indicators yet
**Fix**: Run GIBD health check
```bash
python -c "from src.tasks.gibd_sync import verify_data_freshness; print(verify_data_freshness())"
```

### Issue: Permission denied on GIBD tables

**Cause**: User doesn't have read access
**Fix**: Contact GIBD admin to grant SELECT permissions
```sql
GRANT SELECT ON ws_dse_daily_prices TO ws_gibd;
GRANT SELECT ON indicators TO ws_gibd;
```

---

## Additional Resources

- **Complete Integration Report**: [GIBD_INTEGRATION_COMPLETE.md](../GIBD_INTEGRATION_COMPLETE.md)
- **Database Models**: [src/database/models.py](../src/database/models.py)
- **Migration Files**: [alembic/versions/](../alembic/versions/)
- **GIBDIndicatorReader**: [src/database/gibd_indicator_reader.py](../src/database/gibd_indicator_reader.py)
- **GIBD Monitoring Tasks**: [src/tasks/gibd_sync.py](../src/tasks/gibd_sync.py)

---

## Support

For issues or questions:
1. Check this migration guide
2. Review [GIBD_INTEGRATION_COMPLETE.md](../GIBD_INTEGRATION_COMPLETE.md)
3. Check Alembic migration history: `alembic history`
4. Verify database connectivity with verification script

---

**Migration Complete**: December 22, 2025
**Status**: ✅ Production Ready
