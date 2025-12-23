# Project Instructions for Claude

## Important Guidelines

### Clarification Before Execution

**IMPORTANT**: When instructions are ambiguous or could be interpreted in multiple ways, always ask clarifying questions before executing. This includes:

- Database names, table names, or schema changes
- File paths or directory structures
- API endpoints or external service configurations
- Naming conventions (class names, variable names, etc.)
- Architectural decisions that affect multiple files

Do NOT assume - ask the user to confirm before making changes that could be difficult to undo.

## Project Overview

Quant-Flow is a quantitative trading signal analysis system for the Dhaka Stock Exchange (DSE).

## Database Architecture

### Main Database: `ws_gibd_dse_daily_trades`
- Contains: `ws_dse_daily_prices`, `indicators`, `stock_profiles`, `signal_history`, `market_regimes`
- Connection: Use `get_db_context()` from `src.database.connection`

### Company Info Database: `ws_gibd_dse_company_info`
- Contains: `company` table with DSE sector classifications
- Connection: Use `get_company_info_db_context()` from `src.database.connection`
- Model: `Company` in `src.database.models`

## Key Components

- **SectorManager** (`src/sectors/manager.py`): Manages sector lookups from external company database
- **AdaptiveSignalEngine** (`src/fast_track/signal_engine.py`): Generates trading signals
- **CLI** (`src/cli/main.py`): Command-line interface for analysis

## CLI Commands

### Analyze a Stock
```bash
quant-flow analyze GP                    # Analyze single stock
quant-flow analyze GP --verbose          # With detailed output
quant-flow analyze GP --date 2025-12-20  # For specific date
```

### Scan for Signals
```bash
quant-flow scan                           # Find BUY signals (default threshold: 0.4)
quant-flow scan --type SELL               # Find SELL signals
quant-flow scan --buy-threshold 0.3       # Lower threshold = more signals
quant-flow scan --sell-threshold -0.3     # Higher threshold = more SELL signals
quant-flow scan --type all --limit 50     # Show top 50 by absolute score
quant-flow scan -v --output results.json  # Verbose + save to file
```

### Signal Thresholds

The system uses configurable thresholds for signal classification:
- **BUY**: total_score >= buy_threshold (default: 0.4)
- **SELL**: total_score <= sell_threshold (default: -0.4)
- **HOLD**: between sell_threshold and buy_threshold

Programmatic usage:
```python
from src.fast_track.signal_engine import AdaptiveSignalEngine

# Default thresholds
engine = AdaptiveSignalEngine()  # BUY >= 0.4, SELL <= -0.4

# Custom thresholds for more sensitive signals
engine = AdaptiveSignalEngine(buy_threshold=0.3, sell_threshold=-0.3)
signal = engine.generate_signal('GP')
```
