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
