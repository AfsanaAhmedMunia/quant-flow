# Test Fixtures

This directory contains sample data and fixtures for testing the Quant-Flow system.

## Files

### sample_market_data.csv
Sample market data for testing data ingestion and analysis pipelines.

**Stocks included:**
- GP (Grameenphone) - Large cap telecom
- SQURPHARMA (Square Pharmaceuticals) - Pharma sector
- BEXIMCO - Conglomerate

**Data format:**
- Columns: date, symbol, open, high, low, close, volume
- Date range: January 2024 (10 trading days)
- Suitable for basic indicator calculations

## Using Fixtures in Tests

### Pytest Fixtures (conftest.py)

The main fixtures are defined in `tests/conftest.py`:

```python
def test_something(sample_stock_data):
    # Use the fixture
    assert len(sample_stock_data) > 0
    assert sample_stock_data[0]["symbol"] == "GP"
```

### Available Fixtures

#### Data Fixtures
- `sample_stock_data` - 220 days of GP stock data
- `sample_stock_data_sparse` - Data with gaps for testing sparse data handling
- `sample_indicators` - Pre-calculated technical indicators
- `sample_stock_profile` - Stock profile with calibrated thresholds

#### Mock Fixtures
- `mock_ollama` - Mock Ollama LLM responses
- `mock_redis` - Mock Redis cache
- `mock_celery_task` - Mock Celery task

#### Database Fixtures
- `db_session` - Database session (placeholder)
- `clean_db` - Clean database for each test

#### Configuration Fixtures
- `sample_config` - Agent configuration
- `test_env` - Test environment variables
- `test_data_dir` - Path to this fixtures directory

#### Utility Fixtures
- `temp_directory` - Temporary directory for file operations
- `capture_logs` - Capture log messages
- `benchmark_config` - Performance benchmark configuration

## Adding New Fixtures

### 1. Add to conftest.py

```python
@pytest.fixture
def my_custom_fixture():
    # Setup
    data = create_test_data()
    yield data
    # Teardown (optional)
    cleanup(data)
```

### 2. Add Data Files

Place CSV, JSON, or other data files in this directory:

```
tests/fixtures/
├── sample_market_data.csv
├── sample_signals.json          # Add new fixture files
├── sample_backtest_results.csv
└── README.md                     # Update this file
```

### 3. Document Usage

Update this README with:
- File description
- Data format
- Example usage

## Fixture Scopes

Pytest fixtures can have different scopes:

- `function` (default) - Run once per test function
- `class` - Run once per test class
- `module` - Run once per test module
- `session` - Run once per test session

Example:
```python
@pytest.fixture(scope="session")
def expensive_setup():
    # This runs only once for the entire test session
    return setup_database()
```

## Best Practices

1. **Keep fixtures small** - Only include data necessary for testing
2. **Use realistic data** - Match production data patterns
3. **Document edge cases** - Explain unusual values or patterns
4. **Avoid hardcoded paths** - Use `test_data_dir` fixture
5. **Clean up** - Use yield to ensure cleanup runs

## Example Test Using Fixtures

```python
import pytest

@pytest.mark.unit
def test_indicator_calculation(sample_stock_data, sample_config):
    """Test RSI calculation with sample data."""
    from src.tools.momentum.rsi import calculate_rsi

    # Use fixture data
    result = calculate_rsi(sample_stock_data, period=14)

    # Assertions
    assert result is not None
    assert len(result) > 0
    assert all(0 <= val <= 100 for val in result if val is not None)
```

## Loading CSV Fixtures

```python
import pandas as pd
from pathlib import Path

def test_with_csv_data(test_data_dir):
    # Load CSV fixture
    csv_path = test_data_dir / "sample_market_data.csv"
    df = pd.read_csv(csv_path)

    assert len(df) > 0
    assert "symbol" in df.columns
```

## Performance Testing

For performance tests, use the `benchmark_config` fixture:

```python
@pytest.mark.performance
def test_calculation_speed(sample_stock_data, benchmark_config):
    import time

    start = time.time()
    # Run calculation
    result = expensive_calculation(sample_stock_data)
    elapsed_ms = (time.time() - start) * 1000

    assert elapsed_ms < benchmark_config["max_time_ms"]
```

## Integration Tests

For integration tests requiring database setup:

```python
@pytest.mark.integration
def test_database_operations(clean_db, sample_stock_data):
    # clean_db provides a fresh database session
    for record in sample_stock_data:
        clean_db.add(StockData(**record))
    clean_db.commit()

    # Verify
    count = clean_db.query(StockData).count()
    assert count == len(sample_stock_data)
```
