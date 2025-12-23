# Signal Generation Research Handoff

**Created**: 2025-12-23
**Purpose**: Research and improve signal generation to achieve industry-standard accuracy

---

## Executive Summary

The current signal generation system uses a multi-factor scoring approach with adaptive thresholds. While functional, the scoring methodology needs research and validation against industry standards to improve signal accuracy and reduce false positives.

---

## Current Implementation Overview

### Signal Engine Location
- **Main File**: [signal_engine.py](src/fast_track/signal_engine.py)
- **Class**: `AdaptiveSignalEngine`

### Current Scoring Components

| Component | Weight | Score Range | Description |
|-----------|--------|-------------|-------------|
| Momentum | 30% | -1.0 to +1.0 | RSI + MACD histogram |
| Trend | 25% | -1.0 to +1.0 | SMA alignment + ADX strength |
| Volume | 15% | -1.0 to +1.0 | Relative volume (RVOL) |
| Volatility | 5% | -1.0 to +1.0 | Stock volatility category |
| Sector | 10% | -1.0 to +1.0 | Relative strength vs sector |
| Support/Resistance | 10% | -0.6 to +0.6 | Proximity to S/R levels |
| Timeframe Alignment | 5% | -1.0 to +1.0 | Multi-timeframe confirmation |

### Current Thresholds (After Recent Fix)
- **BUY**: total_score >= 0.4
- **SELL**: total_score <= -0.4
- **HOLD**: -0.4 < total_score < 0.4

---

## Research Areas Needed

### 1. RSI Methodology Research

**Current Implementation** ([signal_engine.py:395-441](src/fast_track/signal_engine.py#L395-L441)):
```python
# Uses adaptive thresholds from stock profile
if rsi >= overbought:
    score = -((rsi - overbought) / (100 - overbought))
elif rsi <= oversold:
    score = (oversold - rsi) / oversold
else:
    # Neutral zone - boosted scoring (±0.6)
    mid = (overbought + oversold) / 2
    score = ±0.6 * ((rsi - mid) / (range))
```

**Research Questions**:
1. What are industry-standard RSI thresholds for different market conditions?
2. Should RSI divergence be incorporated? (price makes new high but RSI doesn't)
3. How do professional quant systems weight RSI vs other momentum indicators?
4. Is Wilder's original RSI formula optimal, or should modified versions be used?

**Reference Papers**:
- Wilder, J.W. (1978) "New Concepts in Technical Trading Systems"
- Chong, T.T.L. & Ng, W.K. (2008) "Technical Analysis and the London Stock Exchange"

---

### 2. MACD Enhancement Research

**Current Implementation**:
- Only uses MACD histogram direction (+0.2/-0.2 bonus)
- Does not consider histogram momentum or signal line crossovers

**Research Questions**:
1. What is the optimal MACD parameter set (12,26,9 is standard, but is it optimal)?
2. Should MACD histogram acceleration be factored in?
3. How should signal line crossovers be weighted?
4. What about MACD divergence detection?

**Industry Approaches**:
- Gerald Appel's original MACD methodology
- Triple Screen Trading System (Elder)
- MACD-histogram divergence trading

---

### 3. Scoring Weight Optimization

**Current Weights** (hardcoded):
```python
weights = {
    'momentum': 0.30,
    'trend': 0.25,
    'volume': 0.15,
    'volatility': 0.05,
    'sector': 0.10,
    'support_resistance': 0.10,
    'timeframe_alignment': 0.05,
}
```

**Research Questions**:
1. Should weights be dynamic based on market regime?
2. How can we optimize weights using historical data (backtesting)?
3. What do academic studies say about optimal factor weightings?
4. Should we use machine learning to learn optimal weights?

**Approaches to Research**:
- Grid search optimization
- Genetic algorithms for weight optimization
- Walk-forward analysis
- Out-of-sample validation

---

### 4. ADX Trend Strength Integration

**Current Implementation** ([signal_engine.py:443-486](src/fast_track/signal_engine.py#L443-L486)):
- ADX > 30: Amplify trend score by 1.5x
- ADX < 20: Dampen trend score by 0.5x

**Research Questions**:
1. Are the 20/30 thresholds optimal for DSE market?
2. Should ADX direction (+DI/-DI) be incorporated?
3. How does ADX correlate with signal success rates?

---

### 5. Support/Resistance Detection

**Current Implementation**:
- Uses pivot-based S/R from StockCalibrator
- Simple percentage-based proximity scoring

**Research Questions**:
1. What are industry-standard S/R detection algorithms?
2. Should volume profile (VPOC, VAH, VAL) be integrated?
3. How should multiple timeframe S/R be combined?
4. What about dynamic S/R (moving averages as support)?

**Industry Methods**:
- Pivot Points (Standard, Fibonacci, Camarilla)
- Volume Profile
- Price Action (swing highs/lows)
- Cluster analysis

---

### 6. Market Regime Detection

**Current Implementation**:
- Basic volatility categorization (high/medium/low)
- No dynamic market regime detection

**Research Questions**:
1. How should bull/bear/sideways markets affect signal generation?
2. What indicators best detect market regime changes?
3. Should different signal thresholds apply in different regimes?

**Industry Approaches**:
- VIX-based regime detection
- Moving average regime filters
- Hidden Markov Models
- Regime-switching models

---

### 7. Signal Confirmation Mechanisms

**Current Implementation**:
- Peer correlation check (simplified)
- Index trend filter (placeholder)
- Multi-timeframe alignment (simplified)

**Research Questions**:
1. How many confirmations should be required for high-confidence signals?
2. What is the optimal confirmation weight balance?
3. Should sector rotation be a signal filter?

---

## Academic Research Resources

### Recommended Papers

1. **Momentum & Mean Reversion**:
   - Jegadeesh & Titman (1993) "Returns to Buying Winners and Selling Losers"
   - Lo & MacKinlay (1988) "Stock Market Prices Do Not Follow Random Walks"

2. **Technical Analysis Efficacy**:
   - Brock, Lakonishok & LeBaron (1992) "Simple Technical Trading Rules and the Stochastic Properties of Stock Returns"
   - Fama & Blume (1966) "Filter Rules and Stock Market Trading Profits"

3. **Factor Models**:
   - Fama & French (1993) "Common Risk Factors in the Returns on Stocks and Bonds"
   - Carhart (1997) "On Persistence in Mutual Fund Performance"

4. **Machine Learning in Trading**:
   - Krauss, Do & Huck (2017) "Deep Neural Networks, Gradient-Boosted Trees, Random Forests"
   - Fischer & Krauss (2018) "Deep Learning with Long Short-Term Memory Networks"

### Industry Resources

1. **QuantConnect** - Open-source algorithmic trading platform with research papers
2. **Quantpedia** - Database of trading strategies with research
3. **SSRN Finance Papers** - Academic pre-prints on quantitative finance
4. **ArXiv q-fin** - Quantitative finance research papers

---

## Suggested Research Methodology

### Phase 1: Literature Review (1-2 weeks)
1. Review academic papers on momentum/mean-reversion strategies
2. Study professional quant fund approaches (Two Sigma, AQR, Renaissance papers)
3. Analyze DSE-specific market microstructure

### Phase 2: Backtesting Framework (1 week)
1. Build comprehensive backtesting system
2. Define success metrics (Sharpe ratio, max drawdown, win rate)
3. Create validation methodology (walk-forward, out-of-sample)

### Phase 3: Parameter Optimization (2-3 weeks)
1. Test RSI threshold variations
2. Optimize MACD parameters
3. Test scoring weight combinations
4. Validate against historical DSE data

### Phase 4: Machine Learning Exploration (2-3 weeks)
1. Feature engineering from current indicators
2. Test classification models (Random Forest, XGBoost, Neural Networks)
3. Compare ML approach vs rule-based approach
4. Ensemble methods if beneficial

### Phase 5: Production Validation (Ongoing)
1. Paper trading validation
2. A/B testing between strategies
3. Continuous monitoring and adjustment

---

## Implementation Suggestions

### Short-term Improvements (Quick Wins)

1. **Add MACD crossover detection**:
```python
# In _score_momentum()
if macd_line > macd_signal and prev_macd_line <= prev_macd_signal:
    score += 0.3  # Bullish crossover
```

2. **Add RSI divergence detection**:
```python
# Detect when price makes new high but RSI doesn't
if price_new_high and not rsi_new_high:
    score -= 0.2  # Bearish divergence warning
```

3. **Dynamic weight adjustment by ADX**:
```python
# When trend is strong, increase trend weight
if adx > 30:
    weights['trend'] = 0.35
    weights['momentum'] = 0.25
```

### Medium-term Improvements

1. **Implement proper backtesting framework**
2. **Add more technical indicators** (Stochastic, Williams %R, CCI)
3. **Implement volume profile analysis**
4. **Add intermarket analysis** (sector rotation signals)

### Long-term Research

1. **Machine learning signal generation**
2. **Reinforcement learning for dynamic weights**
3. **Sentiment analysis integration**
4. **Alternative data sources** (news, social media)

---

## Files to Modify for Research

| File | Purpose |
|------|---------|
| [signal_engine.py](src/fast_track/signal_engine.py) | Core signal generation logic |
| [calibrator.py](src/profiling/calibrator.py) | Stock-specific threshold calibration |
| [manager.py](src/sectors/manager.py) | Sector analysis |
| [outcome_tracker.py](src/backtesting/outcome_tracker.py) | Signal performance tracking |

---

## Success Metrics to Target

| Metric | Current (Estimated) | Target |
|--------|---------------------|--------|
| Signal Accuracy | ~50% | >60% |
| Risk-Adjusted Return | Unknown | Sharpe > 1.0 |
| Max Drawdown | Unknown | <15% |
| Win Rate (BUY signals) | Unknown | >55% |
| False Positive Rate | High | <30% |

---

## Contact Points

- **Codebase Location**: `/Users/mashfiqurrahman/Workspace/wizardsofts/quant-flow`
- **Signal Engine**: [src/fast_track/signal_engine.py](src/fast_track/signal_engine.py)
- **Issues Report**: [docs/ANALYZE_COMMAND_ISSUES.md](docs/ANALYZE_COMMAND_ISSUES.md)

---

## CRITICAL BUG - FIXED (2025-12-23)

### The signal engine was NOT calculating RSI from price data - NOW FIXED

**Problem (RESOLVED)**: When indicators weren't stored in the database, `_fetch_indicators()` returned an empty dict. The `_score_momentum()` method then used `RSI=50` (default) instead of calculating from price data.

**Impact**: ALL signals were wrong. Stocks that should be BUY/SELL were showing as HOLD.

**Evidence (Before Fix)**:
| Stock | Actual RSI | Threshold | Should Be | Was Showing |
|-------|-----------|-----------|-----------|-------------|
| GP | 19.28 | oversold: 30 | **BUY** | HOLD |
| ACI | 84.47 | overbought: 65 | **SELL** | HOLD |

### Fix Applied

Added fallback indicator calculation methods to `AdaptiveSignalEngine`:

1. `_calculate_rsi_from_prices()` - RSI from close prices (pure pandas)
2. `_calculate_macd_histogram_from_prices()` - MACD histogram calculation
3. `_calculate_sma_from_prices()` - Simple moving average
4. `_calculate_adx_from_prices()` - ADX trend strength
5. `_calculate_atr_from_prices()` - Average True Range

**Modified Methods**:
- `_score_momentum()` - Now calculates RSI/MACD from prices if not in database
- `_score_trend()` - Now calculates SMA/ADX from prices if not in database
- `_generate_with_session()` - ATR with fallback calculation

**Implementation Details**:
- Uses pure pandas/numpy (no talib dependency for portability)
- Returns `None` if insufficient data, falls back to neutral defaults with warning
- Handles edge cases: division by zero, NaN values, constant prices

**Test Coverage**: Added `tests/unit/fast_track/test_signal_engine.py` with comprehensive tests.

---

## Summary of Fixes Applied (2025-12-23)

The following fixes were applied:

1. **Duplicate key error fixed** - Upsert logic in outcome_tracker.py
2. **BUY/SELL threshold lowered** - From ±0.6 to ±0.4
3. **Neutral RSI scoring boosted** - From ±0.3 to ±0.6
4. **Decision analysis added to CLI** - Shows WHY signals are generated
5. **Timestamp added to output** - Shows signal date and generation time
6. **--force flag added** - For bypassing cache (placeholder for future use)
7. **CRITICAL: Indicator fallback calculation** - Signal engine now calculates RSI, MACD, SMA, ADX, ATR from price data when not in database

The signal engine now generates accurate signals based on actual price data. Research into industry-standard methodologies for further improvements can continue.
