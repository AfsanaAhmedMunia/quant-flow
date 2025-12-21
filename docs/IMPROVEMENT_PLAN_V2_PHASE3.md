# IMPROVEMENT PLAN V2 - PHASE 3: Intelligent Signal Generation

**Duration:** Weeks 6-7 (2 weeks)
**Prerequisites:** Phase 1 & 2 completed

---

## Phase 3: Intelligent Signal Generation (Weeks 6-7)

### Objectives
- **Implement adaptive thresholds per stock**
- **Create stock profiling system**
- **Add sector-relative analysis**
- **Build intelligent signal generation engine**
- **Implement support/resistance detection**

---

### 3.1 Stock Profiling System (Priority: CRITICAL)

**Task 3.1.1: Historical Calibration Engine**
- **File:** `src/profiling/calibrator.py` (new)
- **Purpose:** Analyze historical data to find optimal thresholds per stock

**Example Scenario:**

```python
class StockCalibrator:
    def calibrate_stock(self, ticker: str) -> StockProfile:
        """
        Analyze last 365 days to find optimal thresholds.

        Process:
        1. Fetch historical price data (1 year)
        2. Calculate indicators for each day
        3. Identify reversal points (where price actually reversed)
        4. Find RSI/MACD values at reversal points
        5. Calculate optimal thresholds
        6. Store in stock_profiles table
        """
        # Fetch 1 year of data
        data = self.db.get_stock_data(ticker, days=365)

        # Find reversal points (local peaks and troughs)
        reversals = self._find_reversals(data['close'])

        # Calculate indicators at reversal points
        rsi = talib.RSI(data['close'], 14)
        macd, signal, hist = talib.MACD(data['close'])

        # Analyze RSI at tops (sell signals)
        rsi_at_tops = [rsi[idx] for idx in reversals['peaks']]
        rsi_overbought = np.percentile(rsi_at_tops, 50)  # Median

        # Analyze RSI at bottoms (buy signals)
        rsi_at_bottoms = [rsi[idx] for idx in reversals['troughs']]
        rsi_oversold = np.percentile(rsi_at_bottoms, 50)

        # Calculate typical volume
        typical_volume = np.median(data['volume'])

        # Determine volatility category
        atr = talib.ATR(data['high'], data['low'], data['close'], 14)
        avg_atr = np.mean(atr)
        price_atr_ratio = avg_atr / data['close'].mean()

        if price_atr_ratio < 0.02:
            volatility_category = "low"
        elif price_atr_ratio < 0.04:
            volatility_category = "medium"
        else:
            volatility_category = "high"

        # Calculate support/resistance levels
        support_resistance = self._find_support_resistance(data['close'])

        # Create profile
        profile = StockProfile(
            scrip=ticker,
            sector=self._get_sector(ticker),
            volatility_category=volatility_category,
            rsi_overbought=rsi_overbought,
            rsi_oversold=rsi_oversold,
            typical_volume=typical_volume,
            support_levels=support_resistance['support'],
            resistance_levels=support_resistance['resistance'],
            last_calibrated_at=datetime.now()
        )

        # Store in database
        self.db.upsert_stock_profile(profile)

        return profile

    def _find_reversals(self, price_series: pd.Series):
        """
        Find local peaks and troughs using scipy.

        Returns:
        {
            'peaks': [45, 89, 134, 201, ...],  # Indices
            'troughs': [67, 112, 178, ...]
        }
        """
        from scipy.signal import argrelextrema

        peaks = argrelextrema(price_series.values, np.greater, order=5)[0]
        troughs = argrelextrema(price_series.values, np.less, order=5)[0]

        return {'peaks': peaks.tolist(), 'troughs': troughs.tolist()}

    def _find_support_resistance(self, price_series: pd.Series):
        """
        Find support/resistance levels using clustering.

        Method:
        1. Find all local peaks/troughs
        2. Cluster similar price levels
        3. Top 3 clusters = key support/resistance
        """
        from sklearn.cluster import DBSCAN

        # Find all extrema
        reversals = self._find_reversals(price_series)
        all_levels = [price_series.iloc[i] for i in reversals['peaks'] + reversals['troughs']]

        if len(all_levels) < 5:
            return {'support': [], 'resistance': []}

        # Cluster (group similar price levels)
        X = np.array(all_levels).reshape(-1, 1)
        clustering = DBSCAN(eps=price_series.mean() * 0.02, min_samples=2).fit(X)

        # Get cluster centers
        labels = clustering.labels_
        centers = []
        for label in set(labels):
            if label == -1:  # Noise
                continue
            cluster_prices = X[labels == label]
            centers.append(np.mean(cluster_prices))

        # Sort and split into support/resistance
        centers.sort()
        current_price = price_series.iloc[-1]

        support = [c for c in centers if c < current_price][-3:]  # 3 levels below
        resistance = [c for c in centers if c > current_price][:3]  # 3 levels above

        return {
            'support': support,
            'resistance': resistance
        }
```

**Example Output:**

```python
# Calibration for GP
profile = calibrator.calibrate_stock("GP")

print(profile)
# StockProfile(
#     scrip='GP',
#     sector='Telecommunication',
#     volatility_category='medium',
#     rsi_overbought=68.5,   # GP reverses at 68.5, not 70
#     rsi_oversold=34.2,     # GP reverses at 34.2, not 30
#     typical_volume=1850000,
#     support_levels=[440.5, 435.0, 428.0],
#     resistance_levels=[455.0, 462.5, 470.0],
#     last_calibrated_at='2025-12-20T10:00:00'
# )

# Calibration for SQURPHARMA
profile = calibrator.calibrate_stock("SQURPHARMA")

print(profile)
# StockProfile(
#     scrip='SQURPHARMA',
#     sector='Pharmaceutical',
#     volatility_category='low',
#     rsi_overbought=72.3,   # SQURPHARMA reverses at 72.3 (more volatile RSI)
#     rsi_oversold=28.5,
#     typical_volume=450000,
#     support_levels=[505.0, 498.0, 490.0],
#     resistance_levels=[520.0, 528.0, 535.0],
#     last_calibrated_at='2025-12-20T10:05:00'
# )
```

**Test Cases:**
1. Calibrate stock with clear reversals → Accurate thresholds
2. Calibrate low-volatility stock → Wider RSI bands
3. Calibrate high-volatility stock → Tighter RSI bands
4. Support/resistance clustering → 3 levels each

**Effort:** 20 hours

**Task 3.1.2: Batch Calibration Script**
- **File:** `scripts/calibrate_all_stocks.py` (new)
- **Purpose:** Calibrate all DSE stocks (one-time + monthly update)

```bash
# Initial calibration (run once)
python scripts/calibrate_all_stocks.py --all

# Monthly recalibration (Celery task)
python scripts/calibrate_all_stocks.py --updated-only
```

**Effort:** 6 hours

---

### 3.2 Sector Analysis (Priority: HIGH)

**Task 3.2.1: Sector Manager**
- **File:** `src/sectors/manager.py` (new)
- **Purpose:** Manage sector definitions and relative performance

**Example Scenario:**

```python
class SectorManager:
    SECTORS = {
        'Banking': ['BRAC', 'DBBL', 'EBL', 'CITYBANK', 'DUTCHBANGLA'],
        'Pharmaceutical': ['SQURPHARMA', 'RENATA', 'BEXIMCO', 'IBN'],
        'Telecommunication': ['GP', 'ROBI'],
        'Fuel & Power': ['PADMAOIL', 'RUPALI', 'UPGDCL'],
        'Engineering': ['BDCOM', 'WALTONHIL'],
        'Food & Allied': ['OLYMPIC', 'ACI', 'BATBC'],
        # ... 20+ sectors
    }

    def get_sector_performance(self, date: datetime.date = None) -> Dict[str, float]:
        """
        Calculate sector-wide performance (average return).

        Example Output:
        {
            'Banking': 0.023,      # +2.3% (sector average)
            'Pharmaceutical': -0.015, # -1.5%
            'Telecommunication': 0.041, # +4.1%
            ...
        }
        """
        date = date or datetime.now().date()
        performance = {}

        for sector, tickers in self.SECTORS.items():
            # Get returns for all stocks in sector
            returns = []
            for ticker in tickers:
                data = self.db.get_stock_data(ticker, days=2)
                if len(data) >= 2:
                    ret = (data['close'].iloc[-1] - data['close'].iloc[-2]) / data['close'].iloc[-2]
                    returns.append(ret)

            # Sector average
            if returns:
                performance[sector] = np.mean(returns)
            else:
                performance[sector] = 0.0

        # Store in market_regimes table
        self.db.store_sector_performance(date, performance)

        return performance

    def get_relative_strength(self, ticker: str, sector: str) -> float:
        """
        Calculate stock performance relative to sector.

        Example:
        - GP return: +5.2%
        - Telecom sector avg: +4.1%
        - Relative strength: +1.1% (outperforming)

        Returns: Outperformance ratio (>1.0 = outperforming)
        """
        # Stock performance
        stock_data = self.db.get_stock_data(ticker, days=2)
        stock_return = (stock_data['close'].iloc[-1] - stock_data['close'].iloc[-2]) / stock_data['close'].iloc[-2]

        # Sector performance
        sector_perf = self.get_sector_performance()
        sector_return = sector_perf.get(sector, 0.0)

        if sector_return == 0:
            return 1.0

        # Relative strength
        return (1 + stock_return) / (1 + sector_return)
```

**Example Usage:**

```python
# Scenario: Sector rotation detection
sector_perf = sector_mgr.get_sector_performance()

print(sector_perf)
# {
#     'Banking': -0.018,      # -1.8% (weak)
#     'Pharmaceutical': 0.032,  # +3.2% (strong)
#     'Telecommunication': 0.025, # +2.5% (strong)
#     'Fuel & Power': -0.005,
#     ...
# }

# Find GP's relative strength
gp_relative = sector_mgr.get_relative_strength('GP', 'Telecommunication')
# Returns: 2.08 (GP +5.2% vs sector +2.5% = outperforming 2.08x)

# Signal adjustment:
# - GP is outperforming its sector → Boost confidence
# - Banking stocks underperforming → Reduce confidence for banking stocks
```

**Test Cases:**
1. Calculate sector performance → All sectors have values
2. Stock outperforming sector → Relative strength > 1.0
3. Stock underperforming sector → Relative strength < 1.0
4. Sector rotation detected → Strong/weak sectors identified

**Effort:** 14 hours

---

### 3.3 Intelligent Signal Engine (Priority: CRITICAL)

**Task 3.3.1: Adaptive Signal Generator**
- **File:** `src/fast_track/signal_engine.py` (enhanced from V1)
- **Purpose:** Generate signals using stock-specific thresholds and sector context

**Example Scenario:**

```python
class AdaptiveSignalEngine:
    def generate_signal(
        self,
        ticker: str,
        indicators: IndicatorResult,
        price_data: pd.DataFrame
    ) -> Signal:
        """
        Generate trading signal with adaptive thresholds.

        Steps:
        1. Load stock profile (custom thresholds)
        2. Calculate base scores (momentum, trend, volume, volatility)
        3. Apply sector-relative adjustment
        4. Check support/resistance proximity
        5. Apply multi-timeframe confirmation
        6. Generate final signal with explainability
        """
        # Step 1: Load profile
        profile = self.db.get_stock_profile(ticker)
        if not profile:
            # Fallback to generic thresholds
            profile = self._get_default_profile(ticker)

        # Step 2: Base scoring
        scores = {
            'momentum': self._score_momentum(indicators, profile),
            'trend': self._score_trend(indicators, profile, price_data),
            'volume': self._score_volume(indicators, profile),
            'volatility': self._score_volatility(indicators, profile)
        }

        # Step 3: Sector adjustment
        sector_adjustment = self._get_sector_adjustment(ticker, profile.sector)
        scores['sector'] = sector_adjustment

        # Step 4: Support/resistance adjustment
        sr_adjustment = self._check_support_resistance(
            price_data['close'].iloc[-1],
            profile.support_levels,
            profile.resistance_levels
        )
        scores['support_resistance'] = sr_adjustment

        # Step 5: Multi-timeframe confirmation
        timeframe_score = self._score_timeframes(indicators.timeframe_analysis)
        scores['timeframe_alignment'] = timeframe_score

        # Step 6: Weighted combination
        weights = {
            'momentum': 0.30,
            'trend': 0.25,
            'volume': 0.15,
            'volatility': 0.05,
            'sector': 0.10,
            'support_resistance': 0.10,
            'timeframe_alignment': 0.05
        }

        total_score = sum(scores[cat] * weights[cat] for cat in scores)

        # Step 7: Classify signal
        if total_score >= 0.6:
            signal_type = SignalType.BUY
        elif total_score <= -0.6:
            signal_type = SignalType.SELL
        else:
            signal_type = SignalType.HOLD

        # Step 8: Calculate confidence
        confidence = min(abs(total_score), 1.0)

        # Step 9: Calculate price targets (NEW)
        targets = self._calculate_targets(
            current_price=price_data['close'].iloc[-1],
            signal_type=signal_type,
            atr=indicators.get('atr')[-1],
            support_resistance=profile
        )

        # Step 10: Build decision tree for explainability
        decision_tree = self._build_decision_tree(scores, weights, indicators, profile)

        return Signal(
            ticker=ticker,
            signal_type=signal_type,
            confidence=confidence,
            entry_price=price_data['close'].iloc[-1],
            target_price=targets['target'],
            stop_loss=targets['stop_loss'],
            risk_reward_ratio=targets['risk_reward'],
            scores=scores,
            indicators=indicators.to_summary(),
            decision_tree=decision_tree,  # NEW: Full audit trail
            timestamp=datetime.now()
        )

    def _score_momentum(self, indicators, profile) -> float:
        """
        Score momentum using stock-specific thresholds.

        Example for GP (profile.rsi_overbought = 68.5):
        - RSI = 72 → Score = -0.85 (strong sell, above GP's threshold)
        - RSI = 65 → Score = 0.5 (bullish, below GP's threshold)

        Example for SQURPHARMA (profile.rsi_overbought = 72.3):
        - RSI = 72 → Score = 0.0 (neutral, at SQURPHARMA's threshold)
        - RSI = 75 → Score = -0.8 (strong sell)
        """
        scores = []
        rsi = indicators.get('rsi')[-1]

        # Adaptive RSI scoring
        if rsi > profile.rsi_overbought:
            # Overbought (bearish)
            excess = (rsi - profile.rsi_overbought) / (100 - profile.rsi_overbought)
            scores.append(-0.8 * min(excess * 2, 1.0))
        elif rsi < profile.rsi_oversold:
            # Oversold (bullish)
            deficit = (profile.rsi_oversold - rsi) / profile.rsi_oversold
            scores.append(0.8 * min(deficit * 2, 1.0))
        else:
            # Neutral zone
            mid = (profile.rsi_overbought + profile.rsi_oversold) / 2
            if rsi > mid:
                scores.append(0.3)  # Slight bullish
            else:
                scores.append(-0.3)  # Slight bearish

        # Check for RSI reversal (trend)
        if indicators.trends.get('rsi_reversal'):
            if indicators.trends['rsi_slope'] < 0:
                scores.append(-0.5)  # Momentum fading
            else:
                scores.append(0.5)  # Momentum building

        # MACD
        macd_hist = indicators.get('macd_hist')[-1]
        if macd_hist > 0:
            scores.append(0.6)
        else:
            scores.append(-0.6)

        return np.mean(scores)

    def _check_support_resistance(self, current_price, support_levels, resistance_levels) -> float:
        """
        Adjust signal based on proximity to support/resistance.

        Example:
        - Price = 450.5, nearest resistance = 455.0 (1% away)
        → Score = -0.3 (near resistance, sell pressure likely)

        - Price = 436.0, nearest support = 435.0 (0.2% away)
        → Score = 0.5 (near support, buy opportunity)
        """
        # Find nearest support
        supports_below = [s for s in support_levels if s < current_price]
        if supports_below:
            nearest_support = max(supports_below)
            support_distance = (current_price - nearest_support) / current_price

            if support_distance < 0.02:  # Within 2%
                return 0.6  # Strong buy (near support)
            elif support_distance < 0.05:  # Within 5%
                return 0.3  # Moderate buy

        # Find nearest resistance
        resistances_above = [r for r in resistance_levels if r > current_price]
        if resistances_above:
            nearest_resistance = min(resistances_above)
            resistance_distance = (nearest_resistance - current_price) / current_price

            if resistance_distance < 0.02:  # Within 2%
                return -0.6  # Strong sell (near resistance)
            elif resistance_distance < 0.05:  # Within 5%
                return -0.3  # Moderate sell

        return 0.0  # Neutral (not near S/R)

    def _get_sector_adjustment(self, ticker: str, sector: str) -> float:
        """
        Adjust signal based on sector performance.

        Example:
        - Pharmaceutical sector: +3.2% (strong)
        - SQURPHARMA: +5.5% (outperforming 1.7x)
        → Adjustment: +0.4 (boost confidence)

        - Banking sector: -1.8% (weak)
        - BRAC: -2.5% (underperforming)
        → Adjustment: -0.3 (reduce confidence)
        """
        relative_strength = self.sector_mgr.get_relative_strength(ticker, sector)

        if relative_strength > 1.5:
            return 0.5  # Strongly outperforming sector
        elif relative_strength > 1.1:
            return 0.3  # Moderately outperforming
        elif relative_strength < 0.7:
            return -0.5  # Strongly underperforming
        elif relative_strength < 0.9:
            return -0.3  # Moderately underperforming
        else:
            return 0.0  # In line with sector

    def _calculate_targets(self, current_price, signal_type, atr, support_resistance):
        """
        Calculate target price, stop-loss, and risk/reward ratio.

        Method:
        - Target: Next resistance level (BUY) or support level (SELL)
        - Stop-loss: 2x ATR away (dynamic based on volatility)
        - Risk/Reward: Target profit / Stop-loss risk
        """
        if signal_type == SignalType.BUY:
            # Target: Nearest resistance
            resistances = [r for r in support_resistance.resistance_levels if r > current_price]
            target = min(resistances) if resistances else current_price * 1.05

            # Stop-loss: 2 ATR below entry
            stop_loss = current_price - (2 * atr)

        elif signal_type == SignalType.SELL:
            # Target: Nearest support
            supports = [s for s in support_resistance.support_levels if s < current_price]
            target = max(supports) if supports else current_price * 0.95

            # Stop-loss: 2 ATR above entry
            stop_loss = current_price + (2 * atr)

        else:  # HOLD
            return {'target': None, 'stop_loss': None, 'risk_reward': None}

        # Risk/Reward
        profit = abs(target - current_price)
        risk = abs(stop_loss - current_price)
        risk_reward = profit / risk if risk > 0 else 0

        return {
            'target': target,
            'stop_loss': stop_loss,
            'risk_reward': risk_reward
        }

    def _build_decision_tree(self, scores, weights, indicators, profile):
        """
        Build explainable decision tree.

        Returns JSON structure showing WHY signal was generated.
        """
        return {
            'scores': scores,
            'weights': weights,
            'total_score': sum(scores[cat] * weights[cat] for cat in scores),
            'reasoning': {
                'momentum': {
                    'rsi': {
                        'value': indicators.get('rsi')[-1],
                        'threshold_overbought': profile.rsi_overbought,
                        'threshold_oversold': profile.rsi_oversold,
                        'interpretation': self._interpret_rsi(indicators.get('rsi')[-1], profile)
                    },
                    'macd': {
                        'histogram': indicators.get('macd_hist')[-1],
                        'interpretation': 'bullish' if indicators.get('macd_hist')[-1] > 0 else 'bearish'
                    }
                },
                'trend': {
                    'sma_alignment': self._check_sma_alignment(indicators),
                    'interpretation': '...'
                },
                'sector': {
                    'sector_name': profile.sector,
                    'sector_performance': '...',
                    'relative_strength': '...'
                },
                # ... more details
            }
        }
```

**Test Cases:**

**Scenario 1: GP - Standard Bullish Signal**
```
Input:
- Ticker: GP
- RSI: 42 (below GP's oversold threshold of 34.2, but rising)
- MACD: Positive histogram
- Price: 445.0
- Nearest support: 440.5 (1% away)
- Sector (Telecom): +2.5%
- GP return: +5.2% (outperforming 2.08x)

Expected Output:
Signal(
    signal_type=BUY,
    confidence=0.82,
    entry_price=445.0,
    target_price=455.0,  # Next resistance
    stop_loss=437.5,     # 2 ATR below
    risk_reward=2.67,    # (455-445)/(445-437.5)
    scores={
        'momentum': 0.65,
        'trend': 0.55,
        'volume': 0.45,
        'volatility': 0.15,
        'sector': 0.50,  # Outperforming
        'support_resistance': 0.60,  # Near support
        'timeframe_alignment': 0.40
    },
    decision_tree={...}  # Full reasoning
)
```

**Scenario 2: SQURPHARMA - Overbought with Reversal**
```
Input:
- Ticker: SQURPHARMA
- RSI: 75 (above SQURPHARMA's 72.3 threshold)
- RSI trend: Reversal detected (peaked at 78)
- MACD: Still positive but declining
- Price: 525.0
- Nearest resistance: 528.0 (0.6% away)
- Sector (Pharma): +3.2%
- SQURPHARMA: +2.8% (underperforming slightly)

Expected Output:
Signal(
    signal_type=SELL,
    confidence=0.75,
    entry_price=525.0,
    target_price=505.0,  # Next support
    stop_loss=533.0,     # 2 ATR above
    risk_reward=2.50,
    scores={
        'momentum': -0.75,  # Overbought + reversal
        'trend': -0.40,
        'volume': -0.20,
        'volatility': 0.10,
        'sector': -0.10,  # Underperforming
        'support_resistance': -0.60,  # Near resistance
        'timeframe_alignment': -0.30
    }
)
```

**Effort:** 24 hours

---

### Phase 3 Deliverables

✅ **Stock Profiling:**
- Calibrated thresholds for all DSE stocks
- Volatility categorization
- Support/resistance levels per stock
- Monthly recalibration job

✅ **Sector Analysis:**
- 20+ sector definitions
- Daily sector performance tracking
- Relative strength calculation
- Sector rotation detection

✅ **Intelligent Signals:**
- Adaptive thresholds (stock-specific)
- Sector-relative adjustments
- Multi-timeframe confirmation
- Support/resistance proximity checks
- Price targets and stop-loss levels
- Risk/reward ratios
- Full decision tree (explainability)

### Phase 3 Testing

**Test Scenarios:**

1. **High-Volatility Stock:**
   - Input: Stock with wide price swings
   - Expected: Lower RSI thresholds, wider stop-loss

2. **Sector Rotation:**
   - Input: Banking down, Pharma up
   - Expected: Banking signals downgraded, Pharma upgraded

3. **Near Resistance:**
   - Input: Price 1% below resistance
   - Expected: Reduced BUY confidence or HOLD

4. **Multi-Timeframe Conflict:**
   - Input: Daily overbought, weekly neutral
   - Expected: Medium confidence, wait recommendation

### 3.4 Swing Trading Signal Enhancements (Priority: CRITICAL - NEW)

**Task 3.4.1: Hold Period Recommendation**
- **Purpose:** Specify expected holding duration for swing trades
- **Method:** Calculate based on volatility + trend strength
- **Logic:**
  - Low volatility + strong trend (ADX > 30) = 7-15 days
  - High volatility + weak trend (ADX < 20) = 3-5 days
  - Medium conditions = 5-10 days (default swing range)
- **Add to Signal Model:** recommended_hold_period tuple (min, max days)
- **Why Critical:** Defines swing trade vs day trade, sets expectation for backtesting
- **Test Case:** GP with ADX 32, low volatility → Hold 10-15 days
- **Effort:** 6 hours

**Task 3.4.2: Earnings Calendar Integration**
- **Purpose:** Avoid holding through earnings announcements (gap risk)
- **Method:** Add next_earnings_date to stock_profiles table
- **Rule:** If signal.hold_period overlaps with earnings → Reduce confidence 50% or skip
- **Data Source:** Manual entry or scrape from DSE announcements
- **Critical for DSE:** Quarterly earnings create 5-10% gaps (risk for swing traders)
- **Test Case:** Signal suggests 10-day hold, earnings in 7 days → Warning added, confidence reduced
- **Effort:** 8 hours

**Task 3.4.3: ATR-Based Target Options**
- **Purpose:** Systematic profit target (not just resistance levels)
- **Method:** Offer both resistance-based and ATR-based targets
- **ATR Formula:** Entry + (4 × ATR) for 1:2 risk/reward ratio
- **Comparison:** If resistance target closer than 4×ATR, use resistance; otherwise use ATR
- **Why Both:** Resistance = market reality, ATR = systematic volatility-adjusted
- **Test Case:** Entry 450, ATR 8, resistance 465 → Target = 465 (closer than 450+32=482)
- **Effort:** 4 hours

**Task 3.4.4: Peer Correlation Check**
- **Purpose:** Confirm sector-wide momentum (cointegration for confirmation)
- **Method:** When signaling SQURPHARMA, check top 3 pharma peers (RENATA, BEXIMCO, IBN)
- **Logic:**
  - 3/4 peers bullish → Sector momentum, boost confidence +0.15
  - 1/4 peers bullish → Stock-specific move, reduce confidence -0.10
- **Store:** Peer tickers in sectors table
- **Use Case:** Avoid false breakouts when stock moves alone while sector weak
- **Test Case:** GP bullish but ROBI bearish → Lower confidence (no telecom sector support)
- **Effort:** 8 hours

**Task 3.4.5: Index Trend Filter**
- **Purpose:** Align trades with broad market direction
- **Method:** Check DSEX (DSE Broad Index) position vs 50-day SMA
- **Rule:**
  - Index above SMA 50 (bull market) → Normal confidence for LONG signals
  - Index below SMA 50 (bear market) → Reduce LONG confidence by 20%
- **Impact:** Prevents fighting the market tide (major cause of swing trade failures)
- **Test Case:** Bullish signal for BATBC, but DSEX in downtrend → Confidence reduced from 0.85 to 0.68
- **Effort:** 4 hours

**Task 3.4.6: Exit Condition Criteria**
- **Purpose:** Define when to close position before target
- **Add to Signal:** exit_conditions list
- **Conditions:**
  1. RSI reversal (peaked and declining 3+ points)
  2. Partial profit (80% of target reached)
  3. Time stop (max hold period exceeded)
  4. Stop-loss hit (2 ATR adverse move)
  5. Sector rotation (sector turns bearish)
- **Why Critical:** Exit discipline is 50% of swing trading success
- **Test Case:** Entered at 450, target 470, current 466 → 80% target hit, exit signal generated
- **Effort:** 6 hours

**Task 3.4.7: Chandelier Trailing Stop (NEW from External Review)**
- **Purpose:** Adaptive trailing stop that moves with price momentum
- **Method:** Dynamic stop based on highest high since entry minus ATR buffer
- **Formula:** Stop = Highest High (since entry) - (2.5 × ATR)
- **Advantages over fixed stop:**
  - Locks in profits as price rises
  - Widens in volatile conditions (ATR-based)
  - Never moves down (only up for long positions)
- **Integration:**
  - Add trailing_stop field to Signal model
  - Update daily via exit checker task
  - Generate EXIT when price < trailing_stop
- **Example:**
  - Entry: 450, ATR: 8, Stop: 430 (2 ATR = 16)
  - Day 3: High = 465, New Stop = 465 - 20 = 445 (locked in 15 points)
  - Day 5: High = 475, New Stop = 475 - 20 = 455 (locked in 25 points)
  - Day 6: Price drops to 453 → EXIT (hit trailing stop)
- **Test Case:** Long uptrend followed by reversal → Trailing stop exits near top, not at fixed stop
- **Effort:** 6 hours

---

### Phase 3 Effort Summary (UPDATED)

| Task Category | Hours |
|---------------|-------|
| Stock Calibrator | 20 |
| Batch Calibration | 6 |
| Sector Manager | 14 |
| Adaptive Signal Engine | 24 |
| **Swing Trading Enhancements** | **42** |
| Testing & Documentation | 16 |
| **TOTAL** | **122 hours (~3 weeks)** |

**Key Additions for Swing Trading:**
- Hold period recommendation (defines swing vs day trade)
- Earnings calendar (prevents gap risk)
- ATR-based targets (systematic profit taking)
- Peer correlation (sector confirmation via cointegration)
- Index trend filter (market alignment)
- Exit condition criteria (disciplined profit taking)
- Chandelier trailing stop (adaptive profit locking)

**Critical Impact:**
These additions transform the system from generic signals to proper swing trading signals with:
- Defined holding periods
- Risk event awareness
- Sector/market context
- Multiple exit strategies

---

*End of Phase 3. Phases 4-6 will be in final segment...*
