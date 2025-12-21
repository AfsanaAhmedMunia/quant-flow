# GIBD Quant Agent - Enhanced System Improvement Plan (V2)

**Date:** 2025-12-20
**Version:** 2.0
**Status:** Awaiting Approval
**Previous Version:** IMPROVEMENT_PLAN.md (V1.0)

---

## Executive Summary

This document outlines a **12-week phased implementation plan** to transform the GIBD Quant Agent from a research-oriented multi-agent system into a **production-grade quantitative trading platform** for the Dhaka Stock Exchange.

### What's New in V2:

**Enhanced from V1 based on detailed analysis:**

1. ✅ **Multi-timeframe analysis** - 5D, 20D, 50D, 200D indicator calculations
2. ✅ **Adaptive thresholds** - Stock-specific calibration (GP's RSI ≠ SQURPHARMA's RSI)
3. ✅ **Incremental calculation** - Update only new day's data, not full 220-day recalculation
4. ✅ **Indicator trend detection** - RSI reversals, BB squeeze, volume trends
5. ✅ **Time-series storage** - Daily snapshots for trend analysis
6. ✅ **Backtesting framework** - Validate signals against actual outcomes
7. ✅ **Market regime detection** - Bull/bear/sideways adaptive rules
8. ✅ **Sector analysis** - Industry-relative signals
9. ✅ **Risk management** - Position sizing, stop-loss, risk/reward
10. ✅ **Data quality monitoring** - Gap detection, anomaly alerts
11. ✅ **Explainability** - Full audit trail of signal decisions

**Approach:** Incremental improvements with minimal disruption to existing functionality. Each phase delivers working features that add value independently.

**Total Effort:** ~700-800 hours (1 senior engineer full-time for 12-14 weeks, or 2 engineers for 7-8 weeks)

**Investment Priority:** **CRITICAL** - Current system cannot fulfill DSE daily analysis requirements

---

## Phase Overview

| Phase | Duration | Key Deliverables | Risk | Business Value | V2 Enhancements |
|-------|----------|------------------|------|----------------|-----------------|
| 1. Foundation & Data Quality | 2 weeks | Security fixes, API, data monitoring | LOW | **CRITICAL** | +Data quality checks |
| 2. Enhanced Fast Track Engine | 3 weeks | Deterministic pipeline, multi-timeframe, trend detection | MEDIUM | **HIGH** | +Indicator trends, time-series |
| 3. Intelligent Signal Generation | 2 weeks | Adaptive thresholds, stock profiling, sector analysis | MEDIUM | **HIGH** | +Stock calibration, sectors |
| 4. Task Queue & Backtesting | 2 weeks | Celery, scheduled jobs, signal validation | MEDIUM | **HIGH** | +Backtesting framework |
| 5. Advanced Optimization | 2 weeks | Incremental calc, multi-layer cache, regime detection | MEDIUM | MEDIUM | +Incremental updates, regimes |
| 6. Production Deployment | 2 weeks | Monitoring, Docker, security, risk management | MEDIUM | **HIGH** | +Risk mgmt, explainability |

**Total Duration:** 12-14 weeks (vs 10 weeks in V1)

**Key Differences from V1:**
- Phase 2 extended (+1 week) for indicator trend detection
- New Phase 3 for intelligent signal generation (stock profiles, sectors)
- Phase 4 includes backtesting (not just task queue)
- Phase 5 focuses on incremental calculation and regime detection

---

## Architectural Enhancements

### Core Principles (V2)

1. **Time-Series First:** Store daily indicator snapshots, reframe on retrieval
2. **Adaptive Intelligence:** Stock-specific thresholds, not one-size-fits-all
3. **Incremental Processing:** Update only new data, cache historical calculations
4. **Trend-Aware Signals:** Analyze indicator trajectories, not just current values
5. **Explainable Decisions:** Full audit trail from data → indicators → signals
6. **Validated Performance:** Backtest before deploying, track actual outcomes

### Database Schema Enhancements

**New Tables:**

```sql
-- Stock-specific calibrated parameters
CREATE TABLE stock_profiles (
    scrip VARCHAR(20) PRIMARY KEY,
    sector VARCHAR(50),
    volatility_category VARCHAR(20),  -- low, medium, high
    rsi_overbought NUMERIC DEFAULT 70,
    rsi_oversold NUMERIC DEFAULT 30,
    macd_sensitivity NUMERIC DEFAULT 1.0,
    typical_volume NUMERIC,
    support_levels JSONB,            -- [450.5, 440.2, 435.0]
    resistance_levels JSONB,         -- [465.0, 470.5, 478.0]
    last_calibrated_at TIMESTAMP,
    calibration_version INTEGER DEFAULT 1,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Enhanced indicators table (daily snapshots)
CREATE TABLE indicators (
    scrip VARCHAR(20) NOT NULL,
    trading_date DATE NOT NULL,
    timeframe VARCHAR(10) DEFAULT 'daily',  -- daily, weekly, monthly
    indicators JSONB NOT NULL,
    indicator_trends JSONB,                  -- NEW: RSI slope, BB squeeze, etc.
    data_quality_score NUMERIC,              -- NEW: 0-1 score
    status VARCHAR(20) DEFAULT 'CALCULATED',
    computed_at TIMESTAMP DEFAULT NOW(),
    version INTEGER DEFAULT 1,
    PRIMARY KEY (scrip, trading_date, timeframe)
);

CREATE INDEX idx_indicators_scrip_date ON indicators(scrip, trading_date DESC);
CREATE INDEX idx_indicators_timeframe ON indicators(timeframe);
CREATE INDEX idx_indicators_trends_gin ON indicators USING GIN (indicator_trends);

-- Signal tracking for backtesting
CREATE TABLE signal_history (
    id SERIAL PRIMARY KEY,
    scrip VARCHAR(20) NOT NULL,
    signal_date DATE NOT NULL,
    signal_type VARCHAR(10),             -- BUY, SELL, HOLD
    confidence NUMERIC,
    entry_price NUMERIC,
    target_price NUMERIC,
    stop_loss NUMERIC,
    risk_reward_ratio NUMERIC,
    indicators_snapshot JSONB,
    decision_tree JSONB,                 -- NEW: Audit trail
    sector VARCHAR(50),
    market_regime VARCHAR(20),           -- bull, bear, sideways
    -- Outcome tracking
    outcome_date DATE,
    outcome_price NUMERIC,
    outcome_return NUMERIC,
    outcome_result VARCHAR(20),          -- success, failure, pending
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_signal_history_scrip_date ON signal_history(scrip, signal_date);
CREATE INDEX idx_signal_history_outcome ON signal_history(outcome_result);

-- Market regime tracking
CREATE TABLE market_regimes (
    regime_date DATE PRIMARY KEY,
    regime_type VARCHAR(20),             -- bull, bear, sideways, volatile
    dse_broad_index NUMERIC,
    volatility_index NUMERIC,
    trend_strength NUMERIC,
    regime_confidence NUMERIC,
    sector_performance JSONB,            -- {banking: 0.02, pharma: -0.01}
    computed_at TIMESTAMP DEFAULT NOW()
);

-- Sector definitions
CREATE TABLE sectors (
    sector_name VARCHAR(50) PRIMARY KEY,
    description TEXT,
    tickers JSONB,                       -- ["GP", "ROBI", "GRAMEENPHONE"]
    sector_indices JSONB,                -- Sector-specific metrics
    created_at TIMESTAMP DEFAULT NOW()
);

-- Data quality log
CREATE TABLE data_quality_log (
    id SERIAL PRIMARY KEY,
    check_date DATE NOT NULL,
    scrip VARCHAR(20),
    issue_type VARCHAR(50),              -- missing_data, price_anomaly, volume_spike
    severity VARCHAR(20),                -- low, medium, high, critical
    details JSONB,
    resolved BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_dq_log_date ON data_quality_log(check_date DESC);
CREATE INDEX idx_dq_log_severity ON data_quality_log(severity) WHERE NOT resolved;
```

---

## Phase 1: Foundation & Data Quality (Weeks 1-2)

### Objectives
- **Fix critical security vulnerabilities**
- **Establish API infrastructure**
- **Enable indicator caching with daily snapshots**
- **Implement data quality monitoring**
- **Increase database capacity**

### Enhanced Tasks

#### 1.1 Security Fixes (Priority: CRITICAL)

**Task 1.1.1: Fix SQL Injection**
- **File:** `src/tools/database.py`
- **Current Issue:**
  ```python
  f"SELECT * FROM ws_dse_daily_prices where txn_scrip='{ticker}' LIMIT {days}"
  ```
- **Fix:**
  ```python
  from sqlalchemy import text

  query = text("""
      SELECT * FROM ws_dse_daily_prices
      WHERE txn_scrip = :ticker
      ORDER BY txn_date DESC
      LIMIT :days
  """)
  df = pd.read_sql(query, engine, params={"ticker": ticker, "days": days})
  ```
- **Test Cases:**
  1. Normal query: `ticker="GP"` → Returns GP data
  2. SQL injection attempt: `ticker="GP'; DROP TABLE ws_dse_daily_prices; --"` → Returns error, table intact
  3. XSS attempt: `ticker="<script>alert('xss')</script>"` → Sanitized/rejected
- **Effort:** 4 hours
- **Deliverable:** Secure parameterized queries for all database operations

**Task 1.1.2: Input Validation**
- Add Pydantic schemas for all user inputs
- **Validation Rules:**
  - Ticker: `^[A-Z0-9]{1,20}$` (uppercase alphanumeric, max 20 chars)
  - Date: ISO format `YYYY-MM-DD`, range: 2010-01-01 to today
  - Days: Integer, range: 1-1000
  - Threshold: Float, range: 0-100
  - Confidence: Float, range: 0.0-1.0
- **Test Cases:**
  1. Valid ticker: `"GP"` → Pass
  2. Invalid ticker (lowercase): `"gp"` → Reject with error
  3. Invalid ticker (special chars): `"GP@#"` → Reject
  4. Future date: `"2026-01-01"` → Reject
  5. Negative days: `days=-10` → Reject
- **Effort:** 6 hours

**Task 1.1.3: Rate Limiting (Basic)**
- Install: `pip install slowapi`
- **Limits:**
  - Anonymous: 20 requests/hour
  - Free tier: 100 requests/hour
  - Basic tier: 1,000 requests/hour
  - Premium tier: 10,000 requests/hour
- **Test Cases:**
  1. User exceeds limit → HTTP 429 (Too Many Requests)
  2. User within limit → Request succeeds
  3. Rate limit resets after 1 hour
- **Effort:** 4 hours

#### 1.2 Data Quality Monitoring (Priority: HIGH - NEW)

**Task 1.2.1: Data Quality Checker**
- **File:** `src/data_quality/checker.py` (new)
- **Checks:**
  1. **Missing Data:** Detect gaps in trading days
  2. **Price Anomalies:** Detect unrealistic price jumps (>20% in 1 day)
  3. **Volume Spikes:** Detect volume >10x average
  4. **OHLC Consistency:** Verify low ≤ open,close ≤ high
  5. **Stuck Prices:** Same close price for 5+ consecutive days
  6. **Zero Volume:** Volume = 0 on trading day

**Example Scenario:**
```python
# Scenario: GP has missing data on 2025-12-18
data = [
    {"date": "2025-12-20", "close": 450.5},
    {"date": "2025-12-19", "close": 448.0},
    # Missing: 2025-12-18
    {"date": "2025-12-17", "close": 445.0}
]

quality_checker.check(data, ticker="GP")
# Returns:
{
    "issues": [
        {
            "type": "missing_data",
            "severity": "medium",
            "date": "2025-12-18",
            "message": "Missing trading day data"
        }
    ],
    "quality_score": 0.85  # 85% data quality
}
```

**Test Cases:**
1. Complete data → quality_score = 1.0
2. 1 missing day → quality_score = 0.95, issue logged
3. Price jump 25% → severity = "high", anomaly flagged
4. Low > High → severity = "critical", data rejected

**Effort:** 12 hours

**Task 1.2.2: Automated Quality Monitoring**
- **Celery Task:** `check_data_quality_daily()`
- **Schedule:** Daily at 4:00 PM (after DSE close at 3:30 PM)
- **Actions:**
  1. Check all tickers for today's data
  2. Log issues to `data_quality_log` table
  3. Send alert if critical issues found (>10% of stocks)
  4. Mark affected stocks as "skip analysis"

**Test Cases:**
1. All stocks have good data → No alerts
2. 50 stocks missing data → Email alert sent
3. Critical issue (price = 0) → Stock skipped in analysis

**Effort:** 8 hours

#### 1.3 Enhanced Indicator Storage (Priority: HIGH - NEW)

**Task 1.3.1: Daily Snapshot Storage**
- **File:** `src/storage/indicator_storage.py` (new)
- **Strategy:** Store indicators for each date separately (not as single blob)

**Example:**
```python
# Instead of storing all 220 days in one row:
# OLD (V1):
indicators = {
    "scrip": "GP",
    "latest_date": "2025-12-20",
    "indicators": {
        "rsi": [55, 58, 62, ..., 72],  # All 220 values
        "macd": [9.5, 10.2, ..., 12.3]
    }
}

# NEW (V2): Store daily snapshots
day1 = {
    "scrip": "GP",
    "trading_date": "2025-12-20",
    "indicators": {"rsi": 72, "macd": 12.3, "sma_20": 450.5},
    "indicator_trends": {  # NEW
        "rsi_slope": -0.5,      # RSI decreasing (72 → 71 → 70)
        "rsi_reversal": True,   # RSI peaked and reversing
        "bb_squeeze": False,
        "volume_trend": "increasing"
    }
}
day2 = {
    "scrip": "GP",
    "trading_date": "2025-12-19",
    "indicators": {"rsi": 68, "macd": 11.8, "sma_20": 448.0},
    "indicator_trends": {...}
}
```

**Benefits:**
- Incremental updates (insert only new day)
- Query flexibility (fetch any date range)
- Efficient caching (cache specific days)
- Trend analysis (compare across days)

**Test Cases:**
1. Insert new day → Single row added
2. Query last 20 days → Returns 20 rows
3. Reframe to time-series → Array of RSI values
4. Update existing day → Upsert replaces old data

**Effort:** 10 hours

**Task 1.3.2: Time-Series Reframing Utility**
- **File:** `src/storage/time_series.py` (new)
- **Purpose:** Convert daily snapshots to time-series for analysis

**Example:**
```python
# Fetch daily snapshots
snapshots = db.query("""
    SELECT trading_date, indicators, indicator_trends
    FROM indicators
    WHERE scrip = 'GP'
    ORDER BY trading_date DESC
    LIMIT 20
""")

# Reframe to time-series
ts = TimeSeriesReframer(snapshots)

rsi_series = ts.get_series('rsi')
# Returns: [72, 68, 62, 58, 55, 52, ...]

macd_series = ts.get_series('macd')
# Returns: [12.3, 11.8, 10.2, 9.5, ...]

# Analyze trends
ts.detect_reversal('rsi', threshold=70)
# Returns: {"reversed": True, "peak_value": 78, "days_ago": 3}

ts.detect_divergence('rsi', price_series)
# Returns: {"divergence": "bearish", "confidence": 0.8}
```

**Test Cases:**
1. Get RSI series for 20 days → Array length = 20
2. Detect RSI reversal (peaked at 78, now 72) → reversed = True
3. Detect bullish divergence → Price down, RSI up
4. Missing data handling → Interpolate or flag gap

**Effort:** 8 hours

#### 1.4 API Infrastructure (Priority: HIGH)

**Task 1.4.1: FastAPI Setup**
- **File:** `src/api/main.py` (new)
- **Structure:**
  ```
  src/api/
  ├── __init__.py
  ├── main.py              # FastAPI app
  ├── dependencies.py      # Auth, DB connections
  ├── models/
  │   ├── requests.py      # Pydantic request models
  │   └── responses.py     # Pydantic response models
  ├── routers/
  │   ├── health.py        # /health, /metrics
  │   ├── screening.py     # /screen
  │   ├── signals.py       # /signals
  │   ├── analysis.py      # /analyze
  │   └── indicators.py    # /indicators (NEW)
  └── middleware/
      ├── auth.py          # JWT authentication
      ├── logging.py       # Request/response logging
      └── quality.py       # NEW: Data quality checks
  ```
- **Effort:** 12 hours

**Task 1.4.2: Core Endpoints (MVP)**
- `GET /health` - Health check with DB/Redis status
- `GET /api/v1/screen` - Stock screening
- `GET /api/v1/signals` - Trading signals
- `GET /api/v1/analyze/{ticker}` - Single stock analysis
- `GET /api/v1/indicators/{ticker}` - NEW: Get indicators with date range
- `GET /api/v1/quality/report` - NEW: Data quality status

**Example: Enhanced Indicators Endpoint**
```
GET /api/v1/indicators/GP?start_date=2025-12-01&end_date=2025-12-20&indicators=rsi,macd,sma_20&include_trends=true

Response:
{
  "success": true,
  "data": {
    "scrip": "GP",
    "timeframe": "daily",
    "date_range": {"start": "2025-12-01", "end": "2025-12-20"},
    "time_series": {
      "rsi": [55, 58, 62, 65, 68, 72, 71, 70, ...],
      "macd": [9.5, 10.2, 10.8, 11.5, 11.8, 12.3, 12.1, ...],
      "sma_20": [440.2, 442.5, 445.0, 447.5, 450.5, ...]
    },
    "trends": {
      "rsi_reversal": true,
      "rsi_peak": 78,
      "rsi_slope": -0.5,
      "bb_squeeze": false,
      "volume_trend": "increasing"
    },
    "quality_score": 0.98,
    "cached": true
  }
}
```

**Test Cases:**
1. Request with date range → Returns time-series data
2. Request single indicator → Returns only requested data
3. Include trends flag → Returns trend analysis
4. Invalid ticker → HTTP 404 with error message
5. Invalid date range → HTTP 400 with validation error

**Effort:** 16 hours

### Phase 1 Deliverables

✅ **Security:**
- SQL injection fixed (parameterized queries)
- Input validation (Pydantic schemas)
- Basic rate limiting (per-tier)

✅ **Data Quality:**
- Automated quality monitoring
- 6 data quality checks implemented
- Alert system for critical issues
- Quality scores for all stocks

✅ **Storage:**
- Daily indicator snapshots
- Time-series reframing utilities
- Indicator trend detection storage
- Enhanced database schema

✅ **API:**
- FastAPI running on port 8000
- 6 core endpoints operational
- Data quality reporting endpoint
- OpenAPI docs at `/docs`

### Phase 1 Testing

**Unit Tests:**
- SQL injection prevention
- Input validation edge cases
- Data quality checker logic
- Time-series reframing

**Integration Tests:**
- End-to-end data quality workflow
- API endpoint responses
- Database snapshot storage

**Test Scenarios:**
1. **Missing Data Scenario:**
   - Input: GP missing 2025-12-18
   - Expected: Issue logged, quality_score = 0.95

2. **Price Anomaly Scenario:**
   - Input: SQURPHARMA jumps 30% in 1 day
   - Expected: Critical alert, analysis skipped

3. **API Query Scenario:**
   - Request: Last 20 days of RSI for GP
   - Expected: Returns time-series array, trends included

### Phase 1 Effort Summary

| Task Category | Hours |
|---------------|-------|
| Security Fixes | 14 |
| Data Quality Monitoring | 20 |
| Enhanced Indicator Storage | 18 |
| API Infrastructure | 28 |
| Testing & Documentation | 12 |
| **TOTAL** | **92 hours (~2 weeks)** |

---

*End of Phase 1. Continue to Phase 2 in next segment...*
