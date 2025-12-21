# IMPROVEMENT PLAN V2 - PHASE 2: Enhanced Fast Track Engine

**Duration:** Weeks 3-5 (3 weeks)
**Prerequisites:** Phase 1 completed

---

## Phase 2: Enhanced Fast Track Engine (Weeks 3-5)

### Objectives
- **Build deterministic indicator pipeline**
- **Implement multi-timeframe analysis**
- **Add indicator trend detection**
- **Implement conditional tool selection**
- **Create time-series analysis utilities**
- **Enable batch processing**

---

### 2.1 Core Indicator Pipeline (Priority: CRITICAL)

**Task 2.1.1: Multi-Timeframe Calculator**
- **File:** `src/fast_track/calculators/multi_timeframe.py` (new)
- **Purpose:** Calculate indicators across multiple timeframes (daily, weekly, monthly)

**Example Scenario:**
```python
class MultiTimeframeCalculator:
    def calculate(self, data: pd.DataFrame, ticker: str):
        """
        Calculate indicators for multiple windows:
        - Short-term: 5, 10, 20 days
        - Medium-term: 50, 100 days
        - Long-term: 200 days
        """
        results = {}

        # RSI across timeframes
        results['rsi_14_5d'] = talib.RSI(data['close'][-5:], 14)
        results['rsi_14_20d'] = talib.RSI(data['close'][-20:], 14)
        results['rsi_14_50d'] = talib.RSI(data['close'][-50:], 14)
        results['rsi_14_200d'] = talib.RSI(data['close'][-200:], 14)

        # SMA across timeframes
        results['sma_20'] = talib.SMA(data['close'], 20)
        results['sma_50'] = talib.SMA(data['close'], 50)
        results['sma_200'] = talib.SMA(data['close'], 200)

        # Timeframe alignment check
        results['timeframe_alignment'] = self._check_alignment(results)

        return results

    def _check_alignment(self, indicators):
        """
        Check if signals align across timeframes.

        Example:
        - Daily RSI > 70 (overbought)
        - Weekly RSI < 70 (not overbought on weekly)
        → Conflict: Potential short-term pullback in long-term uptrend
        """
        short_rsi = indicators['rsi_14_20d'][-1]
        long_rsi = indicators['rsi_14_200d'][-1]

        if short_rsi > 70 and long_rsi > 70:
            return "strong_overbought"  # High confidence SELL
        elif short_rsi > 70 and long_rsi < 70:
            return "short_term_overbought"  # Medium confidence, check trend
        elif short_rsi < 30 and long_rsi < 30:
            return "strong_oversold"  # High confidence BUY
        else:
            return "neutral"
```

**Test Cases:**
1. Strong uptrend (all timeframes bullish) → alignment = "strong_bullish"
2. Short-term overbought, long-term neutral → alignment = "short_term_overbought"
3. Conflicting signals → alignment = "conflicted", confidence reduced

**Effort:** 16 hours

**Task 2.1.2: Indicator Trend Detector**
- **File:** `src/fast_track/analyzers/trend_detector.py` (new)
- **Purpose:** Detect trends and patterns in indicator time-series

**Example Scenarios:**

**Scenario 1: RSI Reversal Detection**
```python
class TrendDetector:
    def detect_rsi_reversal(self, rsi_series: List[float]):
        """
        Detect if RSI has peaked and is reversing.

        Example:
        RSI = [55, 62, 68, 72, 75, 78, 76, 74, 72, 70]
               ↑ Rising    ↑ Peak    ↑ Reversing

        Returns:
        {
            "reversed": True,
            "peak_value": 78,
            "peak_index": 5,
            "current_slope": -2.0,  # Declining at -2 points/day
            "confidence": 0.85
        }
        """
        if len(rsi_series) < 10:
            return {"reversed": False, "reason": "insufficient_data"}

        # Find peak in recent 10 periods
        recent = rsi_series[-10:]
        peak_idx = np.argmax(recent)
        peak_value = recent[peak_idx]

        # Check if peak is in the past (not most recent)
        if peak_idx < len(recent) - 2:
            # Calculate slope after peak
            slope = (recent[-1] - recent[peak_idx]) / (len(recent) - peak_idx - 1)

            if slope < -0.5:  # Declining
                return {
                    "reversed": True,
                    "peak_value": peak_value,
                    "peak_index": peak_idx,
                    "current_slope": slope,
                    "confidence": min(abs(slope) / 5.0, 1.0)
                }

        return {"reversed": False}
```

**Scenario 2: Bollinger Band Squeeze Detection**
```python
def detect_bb_squeeze(self, bb_upper: List[float], bb_lower: List[float]):
    """
    Detect Bollinger Band squeeze (narrowing) and expansion.

    Example:
    Band Width = [12.5, 11.0, 9.5, 8.0, 7.0, 6.5, 6.0, 8.5, 12.0, 15.5]
                  ↑ Narrowing (squeeze)    ↑ Expansion (breakout)

    Returns:
    {
        "pattern": "expansion_after_squeeze",
        "squeeze_duration": 7,  # Days of narrowing
        "expansion_strength": 2.58,  # 2.58x expansion
        "breakout_likely": True,
        "confidence": 0.90
    }
    """
    bandwidth = [(u - l) for u, l in zip(bb_upper, bb_lower)]

    # Find minimum bandwidth (squeeze point)
    min_bw = min(bandwidth[-20:])
    min_idx = bandwidth[-20:].index(min_bw)

    # Calculate average bandwidth before squeeze
    avg_bw_before = np.mean(bandwidth[-20:-20+min_idx]) if min_idx > 0 else min_bw

    # Current bandwidth
    current_bw = bandwidth[-1]

    # Detect expansion
    if current_bw > min_bw * 1.5:
        expansion_strength = current_bw / min_bw
        return {
            "pattern": "expansion_after_squeeze",
            "squeeze_duration": 20 - min_idx,
            "min_bandwidth": min_bw,
            "current_bandwidth": current_bw,
            "expansion_strength": expansion_strength,
            "breakout_likely": True,
            "confidence": min(expansion_strength / 3.0, 1.0)
        }

    # Detect ongoing squeeze
    elif current_bw < avg_bw_before * 0.7:
        return {
            "pattern": "squeeze_ongoing",
            "squeeze_duration": 20 - min_idx,
            "current_bandwidth": current_bw,
            "breakout_likely": False,
            "confidence": 0.6
        }

    return {"pattern": "normal", "breakout_likely": False}
```

**Scenario 3: Volume Trend Detection**
```python
def detect_volume_trend(self, volume_series: List[int]):
    """
    Detect if volume is increasing, decreasing, or spiking.

    Example:
    Volume = [1.2M, 1.3M, 1.5M, 1.8M, 2.2M, 2.8M, 3.5M]
             ↑ Steadily increasing (accumulation)

    Returns:
    {
        "trend": "increasing",
        "rate": 0.15,  # 15% increase per day on average
        "spike_detected": False,
        "significance": "high"  # Statistically significant
    }
    """
    if len(volume_series) < 10:
        return {"trend": "insufficient_data"}

    recent = volume_series[-10:]
    avg_volume = np.mean(recent[:-1])
    current_volume = recent[-1]

    # Detect spike (>3x average)
    if current_volume > avg_volume * 3:
        return {
            "trend": "spike",
            "spike_magnitude": current_volume / avg_volume,
            "significance": "critical"
        }

    # Calculate trend (linear regression slope)
    x = np.arange(len(recent))
    slope, _ = np.polyfit(x, recent, 1)
    rate = slope / avg_volume  # Normalized rate

    if rate > 0.05:  # >5% increase per day
        return {
            "trend": "increasing",
            "rate": rate,
            "spike_detected": False,
            "significance": "high" if rate > 0.10 else "medium"
        }
    elif rate < -0.05:
        return {
            "trend": "decreasing",
            "rate": rate,
            "spike_detected": False,
            "significance": "high" if rate < -0.10 else "medium"
        }
    else:
        return {"trend": "stable", "rate": rate}
```

**Test Cases:**
1. RSI peaks at 78, now 72 → reversed = True
2. BB squeeze for 7 days, then expands 2.5x → breakout_likely = True
3. Volume increasing 15%/day → trend = "increasing", significance = "high"
4. Volume spikes 5x → spike_detected = True

**Effort:** 20 hours

**Task 2.1.3: Conditional Tool Selector**
- **File:** `src/fast_track/selectors/tool_selector.py` (new)
- **Purpose:** Intelligently select which indicators to calculate based on context

**Example Logic:**
```python
class ConditionalToolSelector:
    # Core indicators (always calculated)
    CORE_TOOLS = ['rsi', 'macd', 'sma_20', 'sma_50', 'sma_200', 'bbands', 'atr', 'obv']

    def select_tools(self, context: dict) -> List[str]:
        """
        Select indicators to calculate based on context.

        Context includes:
        - query: User query or analysis type
        - core_results: Results from core indicators
        - stock_profile: Stock-specific characteristics
        """
        tools = self.CORE_TOOLS.copy()

        # Trigger 1: High volatility → Add volatility tools
        if context.get('atr_spike', False):
            tools.extend(['natr', 'trange', 'keltner_channels'])

        # Trigger 2: Price near SMA_200 → Add support/resistance
        price = context.get('current_price')
        sma_200 = context.get('sma_200')
        if price and sma_200 and abs(price - sma_200) / sma_200 < 0.02:  # Within 2%
            tools.extend(['support_resistance', 'pivot_points'])

        # Trigger 3: Strong trend → Add trend-following tools
        if context.get('adx', 0) > 25:
            tools.extend(['adx', 'aroon', 'ppo'])

        # Trigger 4: Sideways market → Add cycle indicators
        if context.get('market_regime') == 'sideways':
            tools.extend(['ht_dcperiod', 'ht_trendmode'])

        # Trigger 5: Query-specific tools
        query = context.get('query', '').lower()
        if 'fibonacci' in query:
            tools.append('fibonacci_retracement')
        if 'divergence' in query:
            tools.extend(['rsi', 'macd', 'obv'])  # Ensure divergence tools
        if 'pattern' in query:
            tools.extend(self._get_pattern_tools())

        return list(set(tools))  # Remove duplicates

    def _get_pattern_tools(self):
        """60+ candlestick pattern recognition tools from TA-Lib"""
        return [
            'hammer', 'inverted_hammer', 'engulfing', 'morning_star',
            'evening_star', 'doji', 'shooting_star', 'hanging_man',
            'harami', 'piercing', 'dark_cloud', 'three_white_soldiers',
            # ... 48 more patterns
        ]
```

**Example Scenarios:**

**Scenario 1: Normal Analysis**
```python
context = {
    'query': 'analyze GP',
    'current_price': 450.5,
    'sma_200': 440.0,
    'atr_spike': False,
    'adx': 18
}

tools = selector.select_tools(context)
# Returns: ['rsi', 'macd', 'sma_20', 'sma_50', 'sma_200', 'bbands', 'atr', 'obv']
# (Only core tools, 8 indicators)
```

**Scenario 2: High Volatility + Strong Trend**
```python
context = {
    'query': 'analyze SQURPHARMA',
    'current_price': 520.0,
    'sma_200': 480.0,
    'atr_spike': True,  # ATR jumped 2x
    'adx': 32  # Strong trend
}

tools = selector.select_tools(context)
# Returns: Core + ['natr', 'trange', 'keltner_channels', 'adx', 'aroon', 'ppo']
# (14 indicators)
```

**Scenario 3: User Requests Fibonacci**
```python
context = {
    'query': 'show fibonacci retracement for BATBC',
    'current_price': 665.0,
    'sma_200': 650.0
}

tools = selector.select_tools(context)
# Returns: Core + ['fibonacci_retracement']
# (9 indicators)
```

**Test Cases:**
1. Normal query → 8 core tools
2. High volatility → Core + 3 volatility tools
3. Price near SMA_200 → Core + support/resistance
4. Fibonacci query → Core + fibonacci tool

**Effort:** 12 hours

---

### 2.2 Indicator Pipeline Implementation (Priority: CRITICAL)

**Task 2.2.1: Build Complete Indicator Pipeline**
- **File:** `src/fast_track/indicator_pipeline.py` (new)
- **Purpose:** Orchestrate all calculator components

**Architecture:**
```python
class IndicatorPipeline:
    def __init__(self, cache: RedisCache, db: DatabaseConnection):
        self.cache = cache
        self.db = db

        # Calculators
        self.multi_timeframe = MultiTimeframeCalculator()
        self.trend_detector = TrendDetector()
        self.tool_selector = ConditionalToolSelector()

        # Individual calculators
        self.calculators = {
            'momentum': MomentumCalculator(),
            'overlap': OverlapCalculator(),
            'volume': VolumeCalculator(),
            'volatility': VolatilityCalculator(),
            'pattern': PatternCalculator()
        }

    def calculate_all(self, ticker: str, date: datetime.date = None) -> IndicatorResult:
        """
        Full indicator calculation pipeline.

        Flow:
        1. Check cache (L1, L2, L3)
        2. If miss, fetch raw data
        3. Check data quality
        4. Select tools based on context
        5. Calculate indicators
        6. Detect trends
        7. Store results (cache + DB)
        8. Return IndicatorResult
        """
        date = date or datetime.now().date()

        # Step 1: Check cache
        cached = self._check_cache(ticker, date)
        if cached:
            return cached

        # Step 2: Fetch historical data (need 220 days for indicators)
        data = self.db.get_stock_data(ticker, days=220)

        # Step 3: Data quality check
        quality = self._check_data_quality(data)
        if quality['score'] < 0.7:
            raise DataQualityError(f"Poor data quality: {quality}")

        # Step 4: Calculate core indicators first
        core_indicators = self._calculate_core(data)

        # Step 5: Build context for tool selection
        context = {
            'current_price': data['close'].iloc[-1],
            'sma_200': core_indicators.get('sma_200', [0])[-1],
            'atr_spike': self._detect_atr_spike(core_indicators['atr']),
            'adx': core_indicators.get('adx', [0])[-1],
            'stock_profile': self.db.get_stock_profile(ticker)
        }

        # Step 6: Select additional tools
        selected_tools = self.tool_selector.select_tools(context)

        # Step 7: Calculate additional indicators
        additional = self._calculate_selected(data, selected_tools)

        # Step 8: Merge results
        all_indicators = {**core_indicators, **additional}

        # Step 9: Detect trends (NEW)
        trends = self.trend_detector.detect_all(all_indicators, data)

        # Step 10: Multi-timeframe analysis (NEW)
        timeframe_data = self.multi_timeframe.calculate(data, ticker)

        # Step 11: Build result
        result = IndicatorResult(
            ticker=ticker,
            date=date,
            indicators=all_indicators,
            trends=trends,
            timeframe_analysis=timeframe_data,
            quality_score=quality['score'],
            tools_used=selected_tools
        )

        # Step 12: Store in cache and DB
        self._store_results(ticker, date, result)

        return result
```

**Test Cases:**
1. Cache hit → Returns in <10ms
2. Cache miss → Calculates and stores
3. Poor data quality → Raises DataQualityError
4. High volatility → Selects additional volatility tools
5. Complete pipeline → All steps executed

**Effort:** 20 hours

**Task 2.2.2: Batch Calculator**
- **File:** `src/fast_track/batch_calculator.py` (new)
- **Purpose:** Process multiple stocks efficiently

**Example:**
```python
class BatchCalculator:
    def calculate_batch(self, tickers: List[str]) -> Dict[str, IndicatorResult]:
        """
        Vectorized batch calculation.

        Strategy:
        1. Fetch all data in single query
        2. Group by ticker
        3. Process in parallel
        4. Store all results

        Performance: 300 stocks in ~30 seconds
        """
        # Single query for all tickers
        all_data = self.db.get_latest_stock_data_bulk(tickers, days=220)

        results = {}

        # Parallel processing
        with ThreadPoolExecutor(max_workers=4) as executor:
            futures = {
                executor.submit(self.pipeline.calculate_all, ticker): ticker
                for ticker in tickers
            }

            for future in as_completed(futures):
                ticker = futures[future]
                try:
                    results[ticker] = future.result()
                except Exception as e:
                    logger.error(f"Failed to calculate {ticker}: {e}")
                    results[ticker] = None

        return results
```

**Test Cases:**
1. Batch 10 stocks → All processed successfully
2. Batch 300 stocks → Completes in <60 seconds
3. One stock fails → Others continue processing
4. All cached → Returns in <1 second

**Effort:** 12 hours

---

### 2.3 CLI Integration (Priority: HIGH)

**Task 2.3.1: Complete Batch CLI Command**
- **File:** `src/cli/commands/batch.py`
- **Current:** Stub implementation
- **Fix:** Integrate Fast Track pipeline

**Example Usage:**
```bash
# Analyze all DSE stocks
python -m src.cli.main batch \
    --mode fast \
    --output ./reports \
    --format json \
    --parallel 4

# Analyze specific tickers
python -m src.cli.main batch \
    --tickers GP,SQURPHARMA,BATBC \
    --mode fast \
    --include-trends

# Analyze from file
python -m src.cli.main batch \
    --ticker-file tickers.txt \
    --mode fast \
    --min-quality-score 0.8
```

**Test Cases:**
1. Batch all stocks → Generates report for 300+ stocks
2. Batch with quality filter → Skips poor-quality stocks
3. Parallel execution → Utilizes all workers
4. Output formats → JSON, CSV, Markdown all work

**Effort:** 10 hours

---

### Phase 2 Deliverables

✅ **Multi-Timeframe Analysis:**
- Indicators calculated across 4 timeframes (5d, 20d, 50d, 200d)
- Timeframe alignment detection
- Conflicting signal identification

✅ **Indicator Trend Detection:**
- RSI reversal detection
- Bollinger Band squeeze/expansion
- Volume trend analysis
- MACD convergence/divergence

✅ **Conditional Tool Selection:**
- 8 core tools (always)
- 6+ conditional tools (context-based)
- Query-driven tool selection
- 60+ pattern tools available

✅ **Fast Track Pipeline:**
- Complete indicator calculation pipeline
- Batch processing (300 stocks in <60s)
- Multi-layer caching integration
- Data quality checks

✅ **CLI Enhancement:**
- Batch command functional
- Parallel execution
- Multiple output formats
- Quality score filtering

### Phase 2 Testing

**Unit Tests:**
- Multi-timeframe calculator
- Each trend detector function
- Tool selector logic
- Cache hit/miss scenarios

**Integration Tests:**
- End-to-end pipeline
- Batch processing workflow
- CLI command execution

**Performance Tests:**
- Single stock calculation: <500ms
- Batch 300 stocks: <60 seconds
- Cache hit: <10ms

**Test Scenarios:**

**Scenario 1: RSI Reversal Signal**
```
Input:
- Ticker: GP
- RSI series: [55, 62, 68, 72, 75, 78, 76, 74, 72, 70]
- Price: Still rising

Expected:
- Reversal detected: True
- Peak: 78
- Slope: -2.0
- Confidence: 0.8
- Signal: Potential SELL (bearish divergence)
```

**Scenario 2: BB Squeeze Breakout**
```
Input:
- Ticker: SQURPHARMA
- BB Width: [12, 11, 9, 7, 6, 6, 6, 9, 14, 18]
- Volume: Increasing

Expected:
- Pattern: expansion_after_squeeze
- Squeeze duration: 7 days
- Expansion: 3x
- Breakout likely: True
- Signal: BUY (with strong volume confirmation)
```

**Scenario 3: Multi-Timeframe Conflict**
```
Input:
- Ticker: BATBC
- Daily RSI: 75 (overbought)
- Weekly RSI: 55 (neutral)
- Monthly RSI: 48 (neutral)

Expected:
- Alignment: short_term_overbought
- Recommendation: Wait for pullback
- Confidence: Medium (conflicting timeframes)
```

### 2.4 Swing Trading Enhancements (Priority: HIGH - NEW)

**Task 2.4.1: Stochastic Crossover Detection**
- **Purpose:** Detect %K crossing above %D while both below 20 (oversold reversal)
- **Use Case:** Swing trade entry when momentum shifts from bearish to bullish
- **Logic:** Classic swing setup - buy when stochastic turns up from oversold zone
- **Test Case:** %K crosses %D at 18 → Entry signal generated
- **Effort:** 4 hours

**Task 2.4.2: MACD Crossover Detection**
- **Purpose:** Detect MACD line crossing above signal line
- **Use Case:** Confirms momentum acceleration for swing entries
- **Logic:** Leading indicator for trend changes (faster than price)
- **Test Case:** MACD crosses signal line → Bullish momentum confirmed
- **Effort:** 3 hours

**Task 2.4.3: Consolidation Pattern Detection**
- **Purpose:** Identify range-bound periods before breakouts
- **Method:** Price trading in tight range (< 5% width) for 7+ days
- **Swing Setup:** Breakout from consolidation = high-probability swing trade
- **Logic:** Low volatility → high volatility (BB squeeze confirms this)
- **Test Case:** 10 days in 3% range, then breaks out → Flag as consolidation breakout
- **Effort:** 6 hours

**Task 2.4.4: Adaptive RVOL Threshold**
- **Purpose:** Stock-specific volume spike detection (not fixed 1.5x threshold)
- **Why:** DSE stocks have varying liquidity - SQURPHARMA 50k/day vs GP 2M/day
- **Method:** Compare current volume vs stock's own historical spike pattern
- **Store in:** stock_profiles.typical_rvol_spike
- **Logic:** If volume > stock's 90th percentile → Significant spike
- **Test Case:** SQURPHARMA 100k volume (2x typical) = spike, even though absolute volume is low
- **Effort:** 3 hours

**Task 2.4.5: Weekly Timeframe Addition**
- **Purpose:** Add weekly trend bias for swing trading
- **Critical Rule:** Only take LONG swings when weekly trend is UP
- **Calculation:** Weekly SMA 50 vs SMA 200, weekly RSI
- **Impact:** Filters out counter-trend swings that fail (improves win rate 15-20%)
- **Test Case:** Daily signal bullish, but weekly in downtrend → Reduce confidence or skip
- **Effort:** 6 hours

**Task 2.4.6: Trend Quality Score (NEW from External Review)**
- **Purpose:** Measure trend reliability using statistical correlation
- **Method:** Calculate R² (coefficient of determination) over 90-day period
- **Formula:** Linear regression of price vs time, R² = 1 - (SSres/SStot)
- **Scoring:**
  - R² > 0.7 → Strong trend (quality score = 0.9)
  - R² 0.4-0.7 → Moderate trend (quality score = 0.6)
  - R² < 0.4 → Weak/choppy trend (quality score = 0.3)
- **Use Case:** Distinguish clean trends from noisy price action
- **Integration:** Add to trend_detector.py, include in signal decision tree
- **Test Case:** 90-day uptrend with R² = 0.82 → High trend quality, boost confidence
- **Effort:** 4 hours

---

### Phase 2 Effort Summary (UPDATED)

| Task Category | Hours |
|---------------|-------|
| Multi-Timeframe Calculator | 16 |
| Trend Detector | 20 |
| Conditional Tool Selector | 12 |
| Indicator Pipeline | 20 |
| Batch Calculator | 12 |
| CLI Integration | 10 |
| **Swing Trading Enhancements** | **26** |
| Testing & Documentation | 20 |
| **TOTAL** | **136 hours (~3.5 weeks)** |

**Key Additions for Swing Trading:**
- Stochastic & MACD crossover detection (momentum reversal signals)
- Consolidation breakout identification (classic swing setup)
- DSE-adapted volume analysis (stock-specific thresholds)
- Weekly timeframe filter (prevents counter-trend failures)
- Trend quality score using R² (distinguishes clean vs choppy trends)

---

*End of Phase 2. Continue to Phase 3 in next segment...*
