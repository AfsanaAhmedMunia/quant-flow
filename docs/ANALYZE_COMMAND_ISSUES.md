# Quant-Flow Analyze Command - Issues Analysis Report

**Generated**: 2025-12-23
**Analyzed Command**: `quant-flow analyze ACI`

---

## Executive Summary

The `analyze` command has **6 major issues** preventing proper signal generation and display. The root cause of "all HOLD signals" is a combination of conservative scoring, high thresholds, and missing data.

---

## Issue #1: Duplicate Key Error (CRITICAL)

**Location**: [outcome_tracker.py:51-110](src/backtesting/outcome_tracker.py#L51-L110)

**Problem**: The `track_signal()` method performs INSERT without checking if a record already exists for (ticker, signal_date).

**Error**:
```
psycopg2.errors.UniqueViolation: duplicate key value violates unique constraint "uq_signal_history_ticker_date"
DETAIL: Key (ticker, signal_date)=(ACI, 2025-12-23) already exists.
```

**Fix Required**: Implement upsert logic - check for existing record first, then UPDATE or INSERT.

```python
# Before INSERT, check if exists:
existing = session.query(SignalHistory).filter(
    SignalHistory.ticker == ticker,
    SignalHistory.signal_date == signal_date
).first()

if existing:
    # Update existing record
    existing.signal_type = signal_type
    existing.confidence = confidence
    # ... update other fields
else:
    # Insert new record
    session.add(new_signal)
```

---

## Issue #2: No Explanation in Output (HIGH)

**Location**: [main.py:114-170](src/cli/main.py#L114-L170) vs [signal_engine.py:739-780](src/fast_track/signal_engine.py#L739-L780)

**Problem**: The decision tree IS generated with full analysis:
- Individual component scores (momentum, trend, volume, volatility, sector, support/resistance, timeframe)
- RSI thresholds and interpretations
- MACD analysis
- Sector relative strength

**BUT** the CLI output NEVER displays this information to users.

**Current Output**:
```
Signal Type:      HOLD
Confidence:       100.0%
Entry Price:      197.00 BDT
```

**Expected Output**:
```
Signal Type:      HOLD
Confidence:       100.0%
Entry Price:      197.00 BDT

DECISION ANALYSIS:
├─ Momentum Score:    0.07 (Neutral RSI at 52.3)
├─ Trend Score:       0.00 (No clear trend)
├─ Volume Score:      0.00 (Below average volume)
├─ Volatility Score:  0.00 (Normal volatility)
├─ Support/Resistance: 0.60 (Near support at 193.43)
└─ Total Score:       0.127 (Below 0.6 threshold for BUY)
```

---

## Issue #3: Missing Technical Parameters (HIGH)

**Location**: [main.py:146-160](src/cli/main.py#L146-L160)

**Problem**: Only 8 basic indicators displayed even with `--verbose`. Missing:
- MACD Histogram value
- ADX (trend strength)
- RVOL (relative volume)
- Bollinger Bands Width
- Stochastic K/D values
- Support/Resistance levels

**Fix**: Expand `key_indicators` dictionary and add interpretations:
```python
# Instead of just "RSI: 52.3", show:
"RSI: 52.3 (NEUTRAL)"  # or OVERBOUGHT/OVERSOLD
```

---

## Issue #4: No Force Recalculation Option (MEDIUM)

**Location**: [main.py:30-48](src/cli/main.py#L30-L48)

**Problem**: No CLI flags to bypass caching or force recalculation.

**Required Options**:
```
--force          Bypass all caches, recalculate everything
--recalibrate    Force stock profile recalibration
--cache-ttl      Override cache TTL (e.g., --cache-ttl 0)
--from-date      Specify analysis start date
--to-date        Specify analysis end date
```

---

## Issue #5: No Timestamp on Signal (HIGH)

**Location**: [main.py:115-130](src/cli/main.py#L115-L130)

**Problem**: JSON output includes `generated_at` timestamp, but CLI output doesn't show:
- Signal date (which trading day this analysis is for)
- Generated at (when the analysis was performed)

**Fix**: Add to CLI output:
```
============================================================
TRADING SIGNAL (2025-12-23)
Generated: 2025-12-23 20:38:54
============================================================
```

---

## Issue #6: All HOLD Signals - Root Cause Analysis (CRITICAL)

**Location**: [signal_engine.py](src/fast_track/signal_engine.py)

### Signal Classification Logic (lines 587-599):
```python
if total_score >= 0.6:
    signal_type = "BUY"
elif total_score <= -0.6:
    signal_type = "SELL"
else:
    signal_type = "HOLD"
```

### Why Everything is HOLD:

#### 1. Scoring Weights (lines 118-127):
```python
weights = {
    'momentum': 0.30,      # 30%
    'trend': 0.25,         # 25%
    'volume': 0.10,        # 10%
    'volatility': 0.10,    # 10%
    'sector': 0.10,        # 10%
    'support_resistance': 0.10,  # 10%
    'timeframe_alignment': 0.05   # 5%
}
```

#### 2. Momentum Scoring is Too Conservative (lines 410-441):
```python
# RSI in neutral zone (30-70) only produces ±0.3 score
if 30 < rsi < 70:
    # Neutral zone - score between -0.3 and 0.3
    momentum_score = (rsi - 50) / 50 * 0.3
```

**Example Calculation for ACI**:
- RSI = 52.3 → momentum_score = (52.3 - 50) / 50 * 0.3 = **0.0138**
- Weighted: 0.0138 × 0.30 = **0.004** contribution to total

#### 3. Mathematical Problem:
Even with PERFECT momentum (score = 1.0):
- Weighted contribution = 1.0 × 0.30 = 0.30
- Need 0.6 total for BUY
- Momentum alone can only provide 50% of requirement

**To reach BUY threshold (0.6), you need**:
- Perfect momentum (0.30) + Perfect trend (0.25) + something else
- This is extremely rare in real markets

#### 4. Missing Data Compounds Problem:
- No stock calibration → loses support/resistance (10%) and sector (10%)
- No sector data → loses another 10%
- Missing up to 30% of potential score

### Fix Options:

**Option A: Lower Thresholds**
```python
if total_score >= 0.4:   # Was 0.6
    signal_type = "BUY"
elif total_score <= -0.4:  # Was -0.6
    signal_type = "SELL"
```

**Option B: Increase Key Weights**
```python
weights = {
    'momentum': 0.45,      # Was 0.30
    'trend': 0.35,         # Was 0.25
    # ... reduce others
}
```

**Option C: Boost Neutral Zone Scoring**
```python
# Instead of ±0.3, use ±0.6
momentum_score = (rsi - 50) / 50 * 0.6
```

**Recommended**: Combination of A + C for immediate improvement.

---

## Summary Table

| Issue | Priority | File | Lines | Fix Complexity |
|-------|----------|------|-------|----------------|
| Duplicate key error | CRITICAL | outcome_tracker.py | 51-110 | Easy |
| No explanation | HIGH | main.py | 114-170 | Medium |
| Missing parameters | HIGH | main.py | 146-160 | Easy |
| No force option | MEDIUM | main.py | 30-48 | Easy |
| No timestamp | HIGH | main.py | 115-130 | Easy |
| All HOLD signals | CRITICAL | signal_engine.py | 118-127, 410-441, 587-599 | Medium |

---

## Recommended Priority Order

1. **Fix duplicate key error** - Breaking functionality
2. **Fix all HOLD signals** - Core feature not working
3. **Add explanation output** - Users need transparency
4. **Add timestamp** - Users need context
5. **Add technical parameters** - Completeness
6. **Add force recalculation** - Power user feature
