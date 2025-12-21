# IMPROVEMENT PLAN V2 - PHASES 4-6: Completion & Production

**Duration:** Weeks 8-13 (6 weeks)
**Prerequisites:** Phases 1-3 completed

---

## Phase 4: Task Queue & Backtesting (Weeks 8-9)

### Objectives
- **Implement Celery task queue**
- **Add scheduled daily jobs**
- **Build backtesting framework**
- **Track signal outcomes**

---

### 4.1 Backtesting Framework (Priority: CRITICAL - NEW)

**Task 4.1.1: Signal Outcome Tracker**
- **File:** `src/backtesting/outcome_tracker.py` (new)
- **Purpose:** Track actual results of generated signals

**Example Scenario:**

```python
class SignalOutcomeTracker:
    def track_signal(self, signal: Signal):
        """
        Store signal in signal_history table for future validation.

        Stores:
        - Signal details (type, confidence, entry price, targets)
        - Indicator snapshot
        - Decision tree (why signal was generated)
        - Market regime at time of signal
        """
        self.db.insert_signal_history(
            scrip=signal.ticker,
            signal_date=datetime.now().date(),
            signal_type=signal.signal_type.value,
            confidence=signal.confidence,
            entry_price=signal.entry_price,
            target_price=signal.target_price,
            stop_loss=signal.stop_loss,
            risk_reward_ratio=signal.risk_reward_ratio,
            indicators_snapshot=signal.indicators,
            decision_tree=signal.decision_tree,
            sector=signal.sector,
            market_regime=self._get_current_regime()
        )

    def update_outcomes(self, lookback_days: int = 7):
        """
        Update outcomes for signals from N days ago.

        For each pending signal:
        1. Check current price vs entry price
        2. Determine if target/stop-loss hit
        3. Calculate actual return
        4. Mark as success/failure
        """
        cutoff_date = datetime.now().date() - timedelta(days=lookback_days)

        pending_signals = self.db.query("""
            SELECT * FROM signal_history
            WHERE outcome_result = 'pending'
            AND signal_date <= :cutoff_date
        """, {'cutoff_date': cutoff_date})

        for signal in pending_signals:
            # Fetch price data since signal date
            price_data = self.db.get_stock_data(
                signal['scrip'],
                start_date=signal['signal_date'],
                end_date=datetime.now().date()
            )

            if len(price_data) == 0:
                continue

            outcome = self._evaluate_outcome(signal, price_data)

            # Update database
            self.db.execute("""
                UPDATE signal_history
                SET outcome_date = :outcome_date,
                    outcome_price = :outcome_price,
                    outcome_return = :outcome_return,
                    outcome_result = :outcome_result
                WHERE id = :signal_id
            """, {
                'outcome_date': outcome['date'],
                'outcome_price': outcome['price'],
                'outcome_return': outcome['return'],
                'outcome_result': outcome['result'],
                'signal_id': signal['id']
            })

    def _evaluate_outcome(self, signal, price_data):
        """
        Evaluate if signal was successful.

        Criteria for BUY signal:
        - Success: Price hit target before stop-loss
        - Failure: Price hit stop-loss before target
        - Partial: Price moved favorably but didn't hit target

        Returns:
        {
            'date': Date when outcome determined,
            'price': Price at outcome,
            'return': Percentage return,
            'result': 'success' | 'failure' | 'partial'
        }
        """
        entry_price = signal['entry_price']
        target = signal['target_price']
        stop_loss = signal['stop_loss']
        signal_type = signal['signal_type']

        if signal_type == 'BUY':
            # Check if target or stop-loss hit
            for idx, row in price_data.iterrows():
                high = row['high']
                low = row['low']
                close = row['close']

                # Target hit
                if high >= target:
                    return {
                        'date': row['date'],
                        'price': target,
                        'return': (target - entry_price) / entry_price,
                        'result': 'success'
                    }

                # Stop-loss hit
                if low <= stop_loss:
                    return {
                        'date': row['date'],
                        'price': stop_loss,
                        'return': (stop_loss - entry_price) / entry_price,
                        'result': 'failure'
                    }

            # Neither hit, check final return
            final_price = price_data['close'].iloc[-1]
            final_return = (final_price - entry_price) / entry_price

            if final_return > 0.02:  # >2% gain
                result = 'partial_success'
            elif final_return < -0.02:  # >2% loss
                result = 'partial_failure'
            else:
                result = 'neutral'

            return {
                'date': price_data['date'].iloc[-1],
                'price': final_price,
                'return': final_return,
                'result': result
            }

        elif signal_type == 'SELL':
            # Similar logic for SELL signals (inverted)
            # ...
            pass
```

**Test Cases:**
1. BUY signal hits target → success
2. BUY signal hits stop-loss → failure
3. BUY signal gains 3% but doesn't hit target → partial_success
4. 7-day lookback updates all pending signals

**Effort:** 16 hours

**Task 4.1.2: Backtesting Analyzer**
- **File:** `src/backtesting/analyzer.py` (new)
- **Purpose:** Analyze historical signal performance

**Example:**

```python
class BacktestAnalyzer:
    def analyze_performance(self, start_date, end_date):
        """
        Generate backtesting report for date range.

        Metrics:
        - Win rate (% of successful signals)
        - Average return per signal
        - Risk-adjusted returns (Sharpe ratio)
        - Performance by confidence level
        - Performance by sector
        - Performance by market regime
        """
        signals = self.db.query("""
            SELECT * FROM signal_history
            WHERE signal_date BETWEEN :start AND :end
            AND outcome_result IS NOT NULL
        """, {'start': start_date, 'end': end_date})

        # Calculate metrics
        total_signals = len(signals)
        successful = [s for s in signals if s['outcome_result'] == 'success']
        failed = [s for s in signals if s['outcome_result'] == 'failure']

        win_rate = len(successful) / total_signals if total_signals > 0 else 0

        avg_return = np.mean([s['outcome_return'] for s in signals])
        std_return = np.std([s['outcome_return'] for s in signals])
        sharpe = avg_return / std_return if std_return > 0 else 0

        # Performance by confidence
        confidence_bins = {
            'high': [s for s in signals if s['confidence'] >= 0.8],
            'medium': [s for s in signals if 0.6 <= s['confidence'] < 0.8],
            'low': [s for s in signals if s['confidence'] < 0.6]
        }

        confidence_performance = {}
        for bin_name, bin_signals in confidence_bins.items():
            if len(bin_signals) > 0:
                win_rate_bin = len([s for s in bin_signals if s['outcome_result'] == 'success']) / len(bin_signals)
                avg_return_bin = np.mean([s['outcome_return'] for s in bin_signals])
                confidence_performance[bin_name] = {
                    'win_rate': win_rate_bin,
                    'avg_return': avg_return_bin,
                    'count': len(bin_signals)
                }

        return {
            'period': {'start': start_date, 'end': end_date},
            'total_signals': total_signals,
            'win_rate': win_rate,
            'avg_return': avg_return,
            'sharpe_ratio': sharpe,
            'by_confidence': confidence_performance,
            'by_sector': self._analyze_by_sector(signals),
            'by_regime': self._analyze_by_regime(signals)
        }
```

**Example Output:**

```json
{
  "period": {"start": "2025-06-01", "end": "2025-12-20"},
  "total_signals": 1250,
  "win_rate": 0.62,
  "avg_return": 0.043,
  "sharpe_ratio": 1.85,
  "by_confidence": {
    "high": {
      "win_rate": 0.75,
      "avg_return": 0.068,
      "count": 450
    },
    "medium": {
      "win_rate": 0.58,
      "avg_return": 0.032,
      "count": 600
    },
    "low": {
      "win_rate": 0.42,
      "avg_return": 0.015,
      "count": 200
    }
  },
  "by_sector": {
    "Pharmaceutical": {"win_rate": 0.72, "avg_return": 0.055},
    "Banking": {"win_rate": 0.48, "avg_return": 0.022}
  },
  "by_regime": {
    "bull": {"win_rate": 0.70, "avg_return": 0.058},
    "bear": {"win_rate": 0.45, "avg_return": 0.018},
    "sideways": {"win_rate": 0.58, "avg_return": 0.035}
  }
}
```

**Effort:** 14 hours

---

### 4.2 Celery Integration (Priority: HIGH)

**Task 4.2.1: Core Celery Tasks**
- **File:** `src/tasks/analysis.py`
- Tasks: `analyze_single_stock`, `daily_market_analysis`, `precompute_indicators`
- **Enhancements from V1:**
  - Use Fast Track pipeline (not swarm)
  - Store signals in signal_history table
  - Update stock profiles monthly

**Effort:** 12 hours

**Task 4.2.2: Backtesting Tasks**
- **File:** `src/tasks/backtesting.py` (new)
- Tasks: `update_signal_outcomes`, `generate_backtest_report`

```python
@app.task
def update_signal_outcomes():
    """Daily task to update signal outcomes (7-day lookback)"""
    tracker = SignalOutcomeTracker(db)
    tracker.update_outcomes(lookback_days=7)

@app.task
def generate_backtest_report(start_date, end_date):
    """Generate backtesting report for date range"""
    analyzer = BacktestAnalyzer(db)
    report = analyzer.analyze_performance(start_date, end_date)
    # Save to file and send email
    return report
```

**Schedule:**
- `update_signal_outcomes`: Daily at 5:30 PM
- `generate_backtest_report`: Weekly on Sunday

**Effort:** 8 hours

---

---

### 4.3 Exit Signal System (Priority: CRITICAL - NEW for Swing Trading)

**Task 4.3.1: Daily Exit Signal Checker**
- **File:** `src/tasks/exit_checker.py` (new)
- **Purpose:** Monitor all open positions and generate EXIT signals based on conditions
- **Celery Task:** Runs daily at 4:00 PM (before market close at 3:30 PM DSE)
- **Logic Flow:**
  1. Fetch all open positions from signal_history (outcome_result = 'pending')
  2. Get current price and latest indicators for each ticker
  3. Check each exit condition defined in original signal
  4. Generate EXIT signal if any condition met
  5. Update signal_history with exit details

**Exit Conditions Checked:**
1. **RSI Reversal:** Momentum peaked and declining (entered on RSI 62, now 58 declining)
2. **Partial Profit:** 80% of target price reached (take profit early)
3. **Time Stop:** Max hold period exceeded (entered 10 days ago, max was 8 days)
4. **Stop-Loss Hit:** Price hit 2 ATR stop-loss (risk management)
5. **Sector Rotation:** Sector turned bearish (peer stocks all declining)
6. **Index Breakdown:** DSEX broke below key support (market risk)
7. **Flat Price Exit (NEW from External Review):** Price trading in <1% range for 3+ consecutive days (momentum died)

**Test Scenarios:**

**Scenario 1: Partial Profit Exit**
- Entry: 450, Target: 470, Current: 466
- 80% achieved: (466-450)/(470-450) = 80%
- Action: Generate EXIT signal, lock in 3.6% profit

**Scenario 2: Time Stop**
- Entered: 2025-12-10, Hold period: 5-10 days, Today: 2025-12-21 (11 days)
- Action: Generate EXIT signal (exceeded max hold)

**Scenario 3: Sector Rotation**
- Entered GP when telecom sector bullish
- Current: ROBI down 5%, telecom sector -2.8%
- Action: Generate EXIT signal (sector turned bearish)

**Scenario 4: Flat Price Exit (NEW)**
- Entered: 450, Current prices last 3 days: [454, 453, 455]
- Range: (455-453)/454 = 0.44% (< 1%)
- Action: Generate EXIT signal (momentum died, capital trapped)

**Effort:** 12 hours

**Task 4.3.2: Exit Signal API Endpoint**
- **Endpoint:** `GET /api/v1/exit-signals?date=today`
- **Purpose:** View all exit signals generated
- **Response:** List of tickers to exit with reasons
- **Integration:** Can be consumed by trading platform or manual review
- **Effort:** 4 hours

**Task 4.3.3: Position Tracker Enhancement**
- **Enhancement:** Track position lifecycle: entry → holding → exit
- **Add to signal_history:**
  - exit_signal_date
  - exit_price
  - exit_reason (rsi_reversal, partial_profit, time_stop, flat_price, etc.)
  - actual_hold_days
  - exit_confidence (how strong was the exit signal)
  - trailing_stop_price (for Chandelier trailing stop tracking)
- **Purpose:** Complete round-trip tracking for backtesting
- **Effort:** 6 hours

---

### Phase 4 Deliverables (UPDATED)

✅ **Backtesting:**
- Signal outcome tracking
- 7-day automatic validation
- Performance analytics
- Win rate, Sharpe ratio, confidence analysis

✅ **Task Queue:**
- Celery operational
- Daily market analysis at 5 PM
- Hourly indicator pre-computation
- Daily signal outcome updates

✅ **Exit Signal System (NEW for Swing Trading):**
- Daily exit condition monitoring
- 7 exit criteria checked automatically (including flat price exit)
- Position lifecycle tracking (entry → exit)
- Chandelier trailing stop tracking
- API endpoint for exit signals
- Complete round-trip for backtesting

### Phase 4 Effort (UPDATED): 75 hours (~2 weeks)

---

## Phase 5: Advanced Optimization (Weeks 10-11)

### Objectives
- **Implement incremental calculation**
- **Optimize caching strategy**
- **Add market regime detection**
- **Performance tuning**

---

### 5.1 Incremental Calculation (Priority: HIGH - NEW)

**Task 5.1.1: Incremental Indicator Calculator**
- **File:** `src/fast_track/incremental_calculator.py` (new)
- **Purpose:** Update only new day's indicators, not full recalculation

**Example:**

```python
class IncrementalCalculator:
    def update_indicators(self, ticker: str, new_day_data: dict):
        """
        Incrementally update indicators for new trading day.

        Instead of recalculating 220 days:
        1. Fetch yesterday's indicator values
        2. Use rolling window calculations
        3. Update only affected values
        4. Store new day's snapshot

        Performance: 10ms vs 500ms full recalculation
        """
        # Fetch previous indicators
        prev_indicators = self.db.get_indicators(ticker, days=1)
        if not prev_indicators:
            # First calculation, do full
            return self.full_calculator.calculate_all(ticker)

        # Fetch recent data (only need last 200 days for SMA_200)
        historical = self.db.get_stock_data(ticker, days=200)

        # Incremental RSI (using Wilder's smoothing)
        prev_rsi = prev_indicators['rsi']
        new_rsi = self._update_rsi(historical['close'], prev_rsi, new_day_data['close'])

        # Incremental SMA (sliding window)
        prev_sma_20 = prev_indicators['sma_20']
        new_sma_20 = self._update_sma(historical['close'][-20:], new_day_data['close'], window=20)

        # Incremental EMA (exponential smoothing)
        prev_ema_12 = prev_indicators['ema_12']
        new_ema_12 = self._update_ema(prev_ema_12, new_day_data['close'], period=12)

        # ... update other indicators

        return {
            'rsi': new_rsi,
            'sma_20': new_sma_20,
            'ema_12': new_ema_12,
            # ...
        }

    def _update_rsi(self, historical_close, prev_rsi, new_close):
        """
        Incremental RSI using Wilder's smoothing.

        Formula:
        RS_new = ((RS_prev * 13) + current_gain) / 14
        RSI_new = 100 - (100 / (1 + RS_new))
        """
        # Calculate price change
        prev_close = historical_close.iloc[-1]
        change = new_close - prev_close

        gain = max(change, 0)
        loss = abs(min(change, 0))

        # Update RS (Relative Strength)
        # Retrieve previous RS from stored state
        prev_rs = (100 / (100 - prev_rsi)) - 1 if prev_rsi < 100 else 1

        avg_gain = ((prev_rs * loss if prev_rs > 0 else 1) * 13 + gain) / 14
        avg_loss = (loss * 13 + loss) / 14

        if avg_loss == 0:
            return 100

        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))

        return rsi

    def _update_sma(self, window_data, new_value, window):
        """
        Incremental SMA: Remove oldest, add newest.

        SMA_new = SMA_old + (new_value - oldest_value) / window
        """
        if len(window_data) < window:
            return np.mean(list(window_data) + [new_value])

        oldest = window_data.iloc[0]
        prev_sma = np.mean(window_data)

        new_sma = prev_sma + (new_value - oldest) / window
        return new_sma
```

**Test Cases:**
1. Full vs incremental RSI → Results match within 0.1
2. Incremental calculation time → <50ms (vs 500ms full)
3. 30 days of incremental updates → Accuracy maintained

**Effort:** 18 hours

---

### 5.2 Market Regime Detection (Priority: MEDIUM - NEW)

**Task 5.2.1: Regime Detector**
- **File:** `src/regime/detector.py` (new)
- **Purpose:** Classify market state (bull, bear, sideways, volatile)

**Example:**

```python
class MarketRegimeDetector:
    def detect_regime(self, date: datetime.date = None) -> MarketRegime:
        """
        Classify current market regime.

        Indicators:
        - DSE Broad Index trend (200-day SMA slope)
        - Volatility (ATR relative to price)
        - Trend strength (ADX of index)
        - Sector breadth (% sectors in uptrend)
        """
        date = date or datetime.now().date()

        # Fetch DSE Broad Index data
        index_data = self.db.get_index_data('DSEX', days=220)

        # Calculate indicators
        sma_200 = talib.SMA(index_data['close'], 200)
        current_index = index_data['close'].iloc[-1]

        # Trend direction
        if current_index > sma_200[-1] * 1.05:  # >5% above SMA
            trend = "uptrend"
        elif current_index < sma_200[-1] * 0.95:  # >5% below SMA
            trend = "downtrend"
        else:
            trend = "sideways"

        # Volatility
        atr = talib.ATR(index_data['high'], index_data['low'], index_data['close'], 14)
        volatility_ratio = atr[-1] / current_index

        if volatility_ratio > 0.03:
            volatility = "high"
        elif volatility_ratio > 0.015:
            volatility = "medium"
        else:
            volatility = "low"

        # Classify regime
        if trend == "uptrend" and volatility == "low":
            regime_type = "bull"
        elif trend == "downtrend" and volatility == "low":
            regime_type = "bear"
        elif volatility == "high":
            regime_type = "volatile"
        else:
            regime_type = "sideways"

        # Confidence
        adx = talib.ADX(index_data['high'], index_data['low'], index_data['close'], 14)
        confidence = min(adx[-1] / 40, 1.0)  # ADX 40+ = high confidence

        # Store regime
        regime = MarketRegime(
            regime_date=date,
            regime_type=regime_type,
            dse_broad_index=current_index,
            volatility_index=volatility_ratio,
            trend_strength=adx[-1],
            regime_confidence=confidence
        )

        self.db.store_market_regime(regime)

        return regime
```

**Adaptive Rules Based on Regime:**

```python
# Adjust signal thresholds based on regime
if regime == "bull":
    # In bull market, be less strict on overbought
    rsi_overbought_threshold *= 1.1  # 70 → 77
    confidence_boost = 0.1

elif regime == "bear":
    # In bear market, be more cautious
    rsi_oversold_threshold *= 0.9  # 30 → 27
    confidence_penalty = -0.1

elif regime == "volatile":
    # In volatile market, require stronger confirmation
    min_confidence_threshold = 0.75  # Higher bar
    stop_loss_multiplier = 1.5  # Wider stops
```

**Effort:** 14 hours

---

### 5.3 Enhanced Caching (Priority: MEDIUM)

**Task 5.3.1: Multi-Layer Cache with Incremental Updates**
- Integrate incremental calculator with cache
- Cache daily snapshots separately
- Invalidate only affected dates

**Effort:** 12 hours

### Phase 5 Deliverables

✅ **Incremental Calculation:**
- 10x faster updates (10ms vs 500ms)
- Maintains accuracy
- Daily updates via Celery

✅ **Market Regime:**
- Bull/bear/sideways/volatile detection
- Regime-adaptive thresholds
- Daily regime tracking

✅ **Optimized Caching:**
- 3-layer cache operational
- Cache hit rate >85%
- Incremental updates

### Phase 5 Effort: 70 hours (~2 weeks)

---

## Phase 6: Production Deployment & Risk Management (Weeks 12-13)

### Objectives
- **Add risk management**
- **Implement monitoring**
- **Deploy with Docker**
- **Add explainability UI**

---

### 6.1 Risk Management (Priority: HIGH - NEW)

**Task 6.1.1: Position Sizing Calculator**
- **File:** `src/risk/position_sizing.py` (new)

**Example:**

```python
class PositionSizer:
    def calculate_position_size(
        self,
        signal: Signal,
        account_balance: float,
        risk_per_trade: float = 0.02  # 2% risk per trade
    ) -> dict:
        """
        Calculate how many shares to buy based on risk.

        Kelly Criterion: f = (bp - q) / b
        Where:
        - f = fraction of capital to wager
        - b = odds (risk/reward ratio)
        - p = probability of win (confidence)
        - q = probability of loss (1 - p)

        Example:
        - Account: 1,000,000 BDT
        - Risk tolerance: 2% = 20,000 BDT
        - Entry: 450 BDT
        - Stop-loss: 437.5 BDT
        - Risk per share: 12.5 BDT
        - Max shares: 20,000 / 12.5 = 1,600 shares
        - Position value: 720,000 BDT (72% of capital - too high!)
        - Adjust: Use Kelly Criterion
        """
        entry_price = signal.entry_price
        stop_loss = signal.stop_loss
        risk_reward = signal.risk_reward_ratio
        confidence = signal.confidence

        # Risk per share
        risk_per_share = abs(entry_price - stop_loss)

        # Max shares based on account risk
        max_risk_amount = account_balance * risk_per_trade
        max_shares_risk = max_risk_amount / risk_per_share

        # Kelly Criterion adjustment
        p = confidence  # Win probability
        q = 1 - p       # Loss probability
        b = risk_reward  # Odds

        kelly_fraction = (b * p - q) / b if b > 0 else 0
        kelly_fraction = max(0, min(kelly_fraction, 0.25))  # Cap at 25%

        # Adjusted position size
        kelly_position_value = account_balance * kelly_fraction
        kelly_shares = kelly_position_value / entry_price

        # Take the minimum (most conservative)
        recommended_shares = min(max_shares_risk, kelly_shares)
        position_value = recommended_shares * entry_price

        return {
            'recommended_shares': int(recommended_shares),
            'position_value': position_value,
            'position_pct': position_value / account_balance,
            'risk_amount': recommended_shares * risk_per_share,
            'risk_pct': (recommended_shares * risk_per_share) / account_balance,
            'kelly_fraction': kelly_fraction,
            'max_loss': recommended_shares * risk_per_share,
            'potential_profit': recommended_shares * (signal.target_price - entry_price)
        }
```

**Effort:** 10 hours

---

### 6.2 Monitoring & Deployment (Priority: CRITICAL)

**Tasks from V1 Phase 5:**
- Prometheus/Grafana (10 hours)
- Docker Compose (16 hours)
- Authentication (12 hours)
- Health checks (6 hours)
- Documentation (8 hours)

**Effort:** 52 hours

---

### 6.3 Explainability Dashboard (Priority: MEDIUM - NEW)

**Task 6.3.1: Signal Explanation API**
- **Endpoint:** `GET /api/v1/signals/{signal_id}/explain`
- Returns decision tree with visualizations

**Example Response:**

```json
{
  "signal_id": 12345,
  "ticker": "GP",
  "signal": "BUY",
  "confidence": 0.82,
  "explanation": {
    "score_breakdown": {
      "momentum": {
        "score": 0.65,
        "weight": 0.30,
        "contribution": 0.195,
        "details": {
          "rsi": {"value": 42, "threshold_oversold": 34.2, "status": "rising"},
          "macd": {"histogram": 0.85, "status": "positive"}
        }
      },
      "sector": {
        "score": 0.50,
        "weight": 0.10,
        "contribution": 0.05,
        "details": {
          "sector_name": "Telecommunication",
          "sector_performance": 0.025,
          "stock_performance": 0.052,
          "relative_strength": 2.08
        }
      }
      // ... more categories
    },
    "key_factors": [
      "Near support level (1% away) - High buy probability",
      "Outperforming sector by 2.08x",
      "RSI rising from oversold territory",
      "Multi-timeframe alignment"
    ],
    "risk_assessment": {
      "stop_loss": 437.5,
      "target": 455.0,
      "risk_reward": 2.67,
      "max_loss_pct": 2.78
    }
  }
}
```

**Effort:** 12 hours

---

### Phase 6 Deliverables

✅ **Risk Management:**
- Position sizing calculator
- Kelly Criterion integration
- Max risk per trade enforcement

✅ **Production:**
- Docker Compose deployment
- Prometheus + Grafana monitoring
- Authentication + authorization
- Health checks

✅ **Explainability:**
- Decision tree API
- Signal explanation endpoint
- Visual breakdown of scores

### Phase 6 Effort: 74 hours (~2 weeks)

---

## Implementation Summary

### Total Effort by Phase (UPDATED with Swing Trading + External Review)

| Phase | Duration | Effort (Hours) | Key Deliverables | Swing Trading Additions | Review Additions |
|-------|----------|----------------|------------------|------------------------|------------------|
| 1. Foundation & Data Quality | 2 weeks | 92 | Security, data quality, storage | - | - |
| 2. Enhanced Fast Track | 3.5 weeks | 136 | Multi-timeframe, trends, pipeline | +26h: Crossovers, consolidation, weekly timeframe | +4h: Trend quality (R²) |
| 3. Intelligent Signals | 3 weeks | 122 | Stock profiles, sectors, adaptive | +42h: Hold periods, earnings, peer correlation, exits | +6h: Chandelier trailing stop |
| 4. Task Queue & Backtesting | 2 weeks | 75 | Celery, signal validation | +25h: Exit signal system | +3h: Flat price exit |
| 5. Advanced Optimization | 2 weeks | 70 | Incremental calc, regimes, cache | - | - |
| 6. Production & Risk Mgmt | 2 weeks | 74 | Docker, monitoring, risk | - | - |
| **TOTAL** | **14.5 weeks** | **569 hours** | **Full swing trading system** | **+93 hours** | **+13 hours** |

### Resource Requirements

**1 Senior Engineer:**
- 13-14 weeks full-time
- 40 hours/week

**2 Engineers (Recommended):**
- 7-8 weeks
- Parallel tracks: Phase 1+2, Phase 3+4, Phase 5+6

---

## Success Metrics (Enhanced from V1)

### Technical Metrics

✅ **Performance:**
- Single stock analysis (Fast Track): <500ms (p95)
- Batch 300 stocks: <60 seconds
- Cache hit rate: >85% (vs 80% in V1)
- Incremental update: <50ms (NEW)

✅ **Accuracy (NEW):**
- Backtest win rate: >60%
- High-confidence signals (>0.8): >70% win rate
- Sharpe ratio: >1.5

✅ **Reliability:**
- Uptime: 99.9%
- Task success rate: >95%
- Data quality score: >0.9 average

### Business Metrics

✅ **Automation:**
- 300+ stocks analyzed daily at 5 PM
- Signal outcomes validated daily
- Stock profiles recalibrated monthly
- Backtest reports generated weekly

✅ **Explainability (NEW):**
- Every signal has full decision tree
- API provides score breakdown
- Users can audit why signals generated

---

## Testing Strategy

### Unit Tests (60% of tests)
- All calculator functions
- Trend detectors
- Tool selectors
- Risk calculators
- Incremental updates

### Integration Tests (30% of tests)
- End-to-end pipeline
- Celery task workflows
- API endpoint flows
- Backtesting system

### System Tests (10% of tests)
- Full daily workflow
- Disaster recovery
- Load testing (1000 req/min)
- Data quality scenarios

---

## Risk Mitigation

### High-Priority Risks

| Risk | Mitigation | Owner |
|------|------------|-------|
| **Backtesting shows poor performance** | Iterate on signal logic, add more factors | Engineering |
| **Incremental calculation drift** | Weekly full recalibration, accuracy monitoring | Engineering |
| **Stock profile calibration errors** | Manual review, statistical validation | Data Science |
| **Regime detection inaccurate** | Multiple regime indicators, confidence thresholds | Engineering |

---

## Files Generated

This plan consists of 4 documents:

1. **IMPROVEMENT_PLAN_V2.md** - Phase 1 (Foundation)
2. **IMPROVEMENT_PLAN_V2_PHASE2.md** - Phase 2 (Fast Track Engine)
3. **IMPROVEMENT_PLAN_V2_PHASE3.md** - Phase 3 (Intelligent Signals)
4. **IMPROVEMENT_PLAN_V2_PHASES4-6.md** - Phases 4-6 (Completion) ← **This file**

---

## Next Steps

1. **Review & Approval** - Stakeholder sign-off
2. **Environment Setup** - Week 0 preparation
3. **Phase 1 Kickoff** - Security fixes, foundation
4. **Weekly Progress Reviews** - Track metrics, adjust plan
5. **Phase Completion Gates** - Testing, validation before next phase

**Ready to begin!**
