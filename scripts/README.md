# Scripts Directory

This directory contains utility scripts for database setup, seeding, and data management.

## Available Scripts

### 1. setup_database.py
**Purpose:** Initial database setup and migration

**Usage:**
```bash
python scripts/setup_database.py
```

**What it does:**
- Creates database if not exists
- Applies Alembic migrations
- Verifies schema

---

### 2. seed_database.py
**Purpose:** Populate database with DSE stock symbols

**Features:**
- Pre-loaded with 75+ DSE stocks
- Add custom stocks
- Load from CSV file
- Clear and re-seed

**Usage:**
```bash
# Seed all DSE stocks (default)
python scripts/seed_database.py

# Clear existing scrips and re-seed
python scripts/seed_database.py --clear

# Add a single ticker
python scripts/seed_database.py --ticker NEWSTOCK --name "New Company" --sector "Banking"

# Load from CSV file
python scripts/seed_database.py --file stocks.csv

# List all scrips in database
python scripts/seed_database.py --list
python scripts/seed_database.py --list --limit 50  # Show 50
python scripts/seed_database.py --list --limit 0   # Show all
```

**CSV Format for --file:**
```csv
symbol,name,sector
GP,Grameenphone Ltd,Telecommunication
SQURPHARMA,Square Pharmaceuticals Ltd,Pharmaceuticals
```

---

### 3. load_sample_data.py
**Purpose:** Load sample OHLCV data for testing

**Features:**
- Loads sample data for GP, SQURPHARMA, BATBC
- ~100 days of historical data
- Useful for development and testing

**Usage:**
```bash
# Load sample data
python scripts/load_sample_data.py

# Clear existing sample data first
python scripts/load_sample_data.py --clear

# Verify loaded data
python scripts/load_sample_data.py --verify

# Load custom CSV file
python scripts/load_sample_data.py --file custom_data.csv
```

**Sample Data CSV Format:**
```csv
symbol,date,open,high,low,close,volume,trades,turnover
GP,2024-01-02,335.50,340.00,333.00,338.20,1250000,5234,422750000
```

---

## Common Workflows

### Initial Setup
```bash
# 1. Create and setup database
python scripts/setup_database.py

# 2. Seed with stock symbols
python scripts/seed_database.py

# 3. Load sample data for testing
python scripts/load_sample_data.py

# 4. Verify everything
python scripts/load_sample_data.py --verify
python scripts/seed_database.py --list
```

### Reset Database
```bash
# Clear and re-seed stocks
python scripts/seed_database.py --clear

# Clear and reload sample data
python scripts/load_sample_data.py --clear
```

### Add New Stocks
```bash
# Add single stock
python scripts/seed_database.py --ticker NEWCO --name "New Company Ltd" --sector "IT-Sector"

# Add multiple from CSV
echo "STOCK1,Company 1,Sector1" > new_stocks.csv
echo "STOCK2,Company 2,Sector2" >> new_stocks.csv
python scripts/seed_database.py --file new_stocks.csv
```

## Environment Variables

All scripts require database connection settings via `.env`:

```bash
DATABASE_URL=postgresql://user:password@localhost:5432/gibd_quant_dev  # pragma: allowlist secret
```

Or individual variables:
```bash
DB_HOST=localhost
DB_PORT=5432
DB_NAME=gibd_quant_dev
DB_USER=your_username
DB_PASSWORD=your_password
```

## Troubleshooting

### "Database not found"
```bash
# Create database first
createdb gibd_quant_dev

# Or use setup script
python scripts/setup_database.py
```

### "No module named 'src'"
```bash
# Install package in development mode
pip install -e .
```

### "Connection refused"
```bash
# Check PostgreSQL is running
pg_isready

# Check your .env file
cat .env

# Test connection
psql -U your_username -d gibd_quant_dev -c "SELECT 1;"
```

### "Scrip not found" when loading data
```bash
# Ensure stocks are seeded first
python scripts/seed_database.py

# Then load data
python scripts/load_sample_data.py
```

## Script Development

When creating new scripts:

1. Use the standard template:
```python
#!/usr/bin/env python3
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.database.connection import get_db_session
```

2. Use argparse for CLI arguments
3. Include logging with proper levels
4. Add error handling
5. Make executable: `chmod +x scripts/your_script.py`
6. Update this README

## See Also

- [Database Models](../src/database/models.py) - ORM model definitions
- [Database Connection](../src/database/connection.py) - Connection management
- [Migrations](../alembic/versions/) - Database migrations
- [Sample Data](../fixtures/sample_stock_data.csv) - Sample OHLCV data
