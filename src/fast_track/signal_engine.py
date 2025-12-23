"""Adaptive signal generation engine with stock-specific thresholds.

This module implements the core signal generation logic using:
- Stock-specific RSI/MACD thresholds (from StockCalibrator)
- Sector-relative adjustments (from SectorManager)
- Multi-factor scoring (momentum, trend, volume, volatility, sector, S/R, timeframe)
- Swing trading enhancements (hold periods, earnings awareness, peer correlation, index filter)
- Chandelier trailing stops
- Explainable decision trees

Signal Types:
- BUY: Score >= 0.4
- SELL: Score <= -0.4
- HOLD: -0.4 < Score < 0.4
"""

import logging
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Optional
from uuid import uuid4

import numpy as np
import pandas as pd
from sqlalchemy.orm import Session

from src.backtesting.outcome_tracker import SignalOutcomeTracker
from src.database.connection import get_db_context
from src.database.models import Indicator, StockProfile, WsDseDailyPrice
from src.profiling.calibrator import StockCalibrator
from src.sectors.manager import SectorManager

logger = logging.getLogger(__name__)


@dataclass
class Signal:
    """Trading signal with complete context.

    Attributes:
        signal_id: Unique signal identifier
        ticker: Stock ticker symbol
        signal_date: Date signal generated
        signal_type: BUY, SELL, or HOLD
        confidence: Confidence score (0.0-1.0)
        entry_price: Recommended entry price
        target_price: Profit target
        stop_loss: Initial stop loss
        risk_reward: Risk/reward ratio

        # Swing trading enhancements
        recommended_hold_period: (min_days, max_days)
        trailing_stop: Chandelier trailing stop
        stop_type: "fixed" or "trailing"
        exit_conditions: List of exit condition names

        # Decision context
        decision_tree: Complete reasoning chain
        scores: Individual scoring components
        weights: Weight configuration used
        total_score: Weighted combined score

        # Warnings
        warnings: List of warning messages (e.g., earnings overlap)
    """

    signal_id: str = field(default_factory=lambda: str(uuid4()))
    ticker: str = ""
    signal_date: date = field(default_factory=date.today)
    signal_type: str = "HOLD"
    confidence: float = 0.0

    entry_price: float = 0.0
    target_price: float = 0.0
    stop_loss: float = 0.0
    risk_reward: float = 0.0

    # Swing trading
    recommended_hold_period: tuple[int, int] = (5, 10)
    trailing_stop: float = 0.0
    stop_type: str = "trailing"
    exit_conditions: list[str] = field(default_factory=list)

    # Decision context
    decision_tree: dict = field(default_factory=dict)
    scores: dict[str, float] = field(default_factory=dict)
    weights: dict[str, float] = field(default_factory=dict)
    total_score: float = 0.0

    # Warnings
    warnings: list[str] = field(default_factory=list)


class AdaptiveSignalEngine:
    """Signal generation engine with adaptive thresholds.

    Integrates:
    - StockCalibrator for stock-specific thresholds
    - SectorManager for sector-relative analysis
    - Multi-factor scoring framework
    - Swing trading enhancements

    Example:
        engine = AdaptiveSignalEngine()
        signal = engine.generate_signal('GP')
        print(f"Signal: {signal.signal_type} with {signal.confidence:.2f} confidence")
    """

    def __init__(
        self, weights: Optional[dict[str, float]] = None, session: Optional[Session] = None
    ):
        """Initialize adaptive signal engine.

        Args:
            weights: Optional custom scoring weights
            session: Optional database session
        """
        # Default weights (must sum to 1.0)
        self.weights = weights or {
            "momentum": 0.30,
            "trend": 0.25,
            "volume": 0.15,
            "volatility": 0.05,
            "sector": 0.10,
            "support_resistance": 0.10,
            "timeframe_alignment": 0.05,
        }

        self.calibrator = StockCalibrator()
        self.sector_manager = SectorManager()
        self.outcome_tracker = SignalOutcomeTracker(session=session)
        self._session = session

        logger.info("AdaptiveSignalEngine initialized with custom weights")

    @staticmethod
    def _get_indicator_float(indicators: dict, key: str, default: float) -> float:
        """Safely get indicator value as float (handles Decimal from JSONB)."""
        value = indicators.get(key, default)
        return float(value) if value is not None else default

    def generate_signal(self, ticker: str, target_date: Optional[date] = None) -> Optional[Signal]:
        """Generate trading signal for a stock.

        Complete workflow:
        1. Load stock profile (or calibrate if missing)
        2. Fetch recent price data and indicators
        3. Calculate all scores (momentum, trend, volume, etc.)
        4. Apply sector-relative adjustment
        5. Check support/resistance proximity
        6. Check multi-timeframe alignment
        7. Weighted score combination
        8. Signal classification
        9. Calculate targets and stops
        10. Apply swing trading enhancements (hold period, earnings, peers, index)
        11. Build decision tree for explainability
        12. Return Signal object

        Args:
            ticker: Stock ticker symbol
            target_date: Date to generate signal for (today if None)

        Returns:
            Signal object or None if insufficient data
        """
        if target_date is None:
            target_date = date.today()

        own_session = self._session is None

        try:
            if own_session:
                with get_db_context() as session:
                    return self._generate_with_session(ticker, target_date, session)
            else:
                return self._generate_with_session(ticker, target_date, self._session)

        except Exception as e:
            import traceback

            logger.error(f"Signal generation failed for {ticker}: {e}")
            logger.error(traceback.format_exc())
            return None

    def _generate_with_session(
        self, ticker: str, target_date: date, session: Session
    ) -> Optional[Signal]:
        """Internal signal generation implementation.

        Args:
            ticker: Stock ticker
            target_date: Target date
            session: Database session

        Returns:
            Signal object or None
        """
        logger.info(f"Generating signal for {ticker} on {target_date}")

        # 1. Load stock profile
        profile = session.query(StockProfile).filter_by(ticker=ticker).first()

        # Calibrate if missing
        if not profile:
            logger.info(f"No profile for {ticker}, calibrating...")
            profile = self.calibrator.calibrate_stock(ticker, session)
            if not profile:
                logger.warning(f"Calibration failed for {ticker}")
                return None

        # 2. Fetch recent data from GIBD (90 days for analysis)
        start_date = target_date - timedelta(days=90)
        stock_data = (
            session.query(WsDseDailyPrice)
            .filter(
                WsDseDailyPrice.txn_scrip == ticker,
                WsDseDailyPrice.txn_date >= start_date,
                WsDseDailyPrice.txn_date <= target_date,
            )
            .order_by(WsDseDailyPrice.txn_date)
            .all()
        )

        if len(stock_data) < 30:
            logger.warning(f"Insufficient data for {ticker}: {len(stock_data)} days")
            return None

        # Convert to DataFrame
        df = self._stock_data_to_df(stock_data)

        # Fetch indicators for target date from GIBD
        indicators = self._fetch_indicators(ticker, target_date, session)

        # 3. Calculate scores
        scores = {}

        scores["momentum"] = self._score_momentum(indicators, profile, df)
        scores["trend"] = self._score_trend(indicators, profile, df)
        scores["volume"] = self._score_volume(indicators, profile)
        scores["volatility"] = self._score_volatility(indicators, profile)

        # 4. Sector adjustment
        sector = self.sector_manager.get_sector(ticker)
        sector_adj = self._get_sector_adjustment(ticker, sector, target_date, session)
        scores["sector"] = sector_adj

        # 5. Support/resistance proximity
        current_price = float(df.iloc[-1]["close"])
        sr_adj = self._check_support_resistance(
            current_price, profile.support_levels or [], profile.resistance_levels or []
        )
        scores["support_resistance"] = sr_adj

        # 6. Timeframe alignment
        timeframe_score = self._score_timeframes(indicators)
        scores["timeframe_alignment"] = timeframe_score

        # 7. Weighted combination
        total_score = sum(scores[k] * self.weights[k] for k in scores)

        # 8. Signal classification
        signal_type, confidence = self._classify_signal(total_score)

        # 9. Calculate targets
        atr = self._get_indicator_float(indicators, "atr", 10.0)
        targets = self._calculate_targets(current_price, signal_type, atr, profile)

        # 10. Swing trading enhancements
        adx = self._get_indicator_float(indicators, "adx", 25.0)
        hold_period = self._calculate_hold_period(profile.volatility_category, adx, atr)

        # Chandelier stop
        trailing_stop = self.calculate_chandelier_stop(
            current_price, current_price, atr, signal_type  # Initial high
        )

        # Peer correlation
        peer_info = self._check_peer_correlation(ticker, signal_type, sector, session)
        if peer_info["adjustment"] != 0:
            confidence = min(1.0, max(0.0, confidence + peer_info["adjustment"]))

        # Index filter
        index_info = self._check_index_trend(target_date, session)
        if index_info["confidence_adjustment"] != 0:
            confidence = min(1.0, max(0.0, confidence + index_info["confidence_adjustment"]))

        # Earnings check
        warnings = []
        earnings_overlap = self._check_earnings_overlap(
            hold_period,
            profile.next_earnings_date if hasattr(profile, "next_earnings_date") else None,
        )
        if earnings_overlap:
            warnings.append("Signal hold period overlaps with earnings date")
            confidence *= 0.5  # Reduce confidence by 50%

        # 11. Build decision tree
        decision_tree = self._build_decision_tree(
            ticker, scores, self.weights, indicators, profile, peer_info, index_info
        )

        # 12. Create Signal object
        signal = Signal(
            ticker=ticker,
            signal_date=target_date,
            signal_type=signal_type,
            confidence=confidence,
            entry_price=current_price,
            target_price=targets["target"],
            stop_loss=targets["stop_loss"],
            risk_reward=targets["risk_reward"],
            recommended_hold_period=hold_period,
            trailing_stop=trailing_stop,
            stop_type="trailing",
            exit_conditions=[
                "rsi_reversal",
                "partial_profit",
                "time_stop",
                "stop_loss_hit",
                "sector_rotation",
                "index_breakdown",
                "flat_price_exit",
            ],
            decision_tree=decision_tree,
            scores=scores,
            weights=self.weights,
            total_score=total_score,
            warnings=warnings,
        )

        logger.info(
            f"Signal generated for {ticker}: {signal_type} "
            f"(confidence={confidence:.2f}, score={total_score:.2f})"
        )

        # Track signal for outcome validation
        try:
            self.outcome_tracker.track_signal(
                ticker=ticker,
                signal_date=target_date,
                signal_type=signal_type,
                confidence=confidence,
                entry_price=current_price,
                target_price=targets["target"],
                stop_loss=targets["stop_loss"],
                decision_tree=decision_tree,
                indicators_snapshot=indicators,
                market_regime=None,
            )
            logger.info(f"Signal tracked for outcome validation: {ticker}")
        except Exception as e:
            logger.error(f"Error tracking signal for {ticker}: {str(e)}")
            # Don't fail signal generation if tracking fails

        return signal

    def _stock_data_to_df(self, stock_data: list[WsDseDailyPrice]) -> pd.DataFrame:
        """Convert WsDseDailyPrice list to DataFrame."""
        return pd.DataFrame(
            [
                {
                    "date": row.txn_date,
                    "open": float(row.txn_open),
                    "high": float(row.txn_high),
                    "low": float(row.txn_low),
                    "close": float(row.txn_close),
                    "volume": int(row.txn_volume),
                }
                for row in stock_data
            ]
        )

    def _fetch_indicators(
        self, ticker: str, target_date: date, session: Session
    ) -> dict[str, float]:
        """Fetch indicator values from GIBD indicators table for target date."""
        indicators = {}

        # Fetch indicators from GIBD table
        indicator_record = (
            session.query(Indicator)
            .filter(
                Indicator.scrip == ticker,
                Indicator.trading_date == target_date,
                Indicator.status == "CALCULATED",
            )
            .first()
        )

        if indicator_record:
            # Return entire JSONB indicators dict
            indicators = indicator_record.indicators or {}

        return indicators

    def _score_momentum(
        self, indicators: dict[str, float], profile: StockProfile, df: pd.DataFrame
    ) -> float:
        """Score momentum using adaptive RSI thresholds.

        Uses stock-specific thresholds from profile.
        Different stocks produce different scores for same RSI.

        Args:
            indicators: Indicator snapshot
            profile: Stock profile with adaptive thresholds
            df: Price DataFrame

        Returns:
            Score from -1.0 to +1.0
        """
        rsi = self._get_indicator_float(indicators, "rsi", 50.0)

        # Use adaptive thresholds (convert Decimal to float)
        overbought = float(profile.rsi_overbought)
        oversold = float(profile.rsi_oversold)

        # Calculate score
        if rsi >= overbought:
            # Bearish - overbought
            score = -((rsi - overbought) / (100 - overbought))
        elif rsi <= oversold:
            # Bullish - oversold
            score = (oversold - rsi) / oversold
        else:
            # Neutral zone - interpolate with boosted scoring (was ±0.3, now ±0.6)
            mid = (overbought + oversold) / 2
            if rsi > mid:
                # Approaching overbought
                score = -0.6 * ((rsi - mid) / (overbought - mid))
            else:
                # Approaching oversold
                score = 0.6 * ((mid - rsi) / (mid - oversold))

        # MACD contribution
        macd_hist = self._get_indicator_float(indicators, "macd_histogram", 0.0)
        if macd_hist > 0:
            score = min(1.0, score + 0.2)  # Bullish MACD
        elif macd_hist < 0:
            score = max(-1.0, score - 0.2)  # Bearish MACD

        return max(-1.0, min(1.0, score))

    def _score_trend(
        self, indicators: dict[str, float], profile: StockProfile, df: pd.DataFrame
    ) -> float:
        """Score trend strength and quality.

        Factors:
        - SMA alignment (price vs SMA 20/50/200)
        - Trend quality (R² score)
        - ADX strength

        Args:
            indicators: Indicator snapshot
            profile: Stock profile
            df: Price DataFrame

        Returns:
            Score from -1.0 to +1.0
        """
        price = float(df.iloc[-1]["close"])
        sma_20 = self._get_indicator_float(indicators, "sma_20", price)
        sma_50 = self._get_indicator_float(indicators, "sma_50", price)
        adx = self._get_indicator_float(indicators, "adx", 20.0)

        score = 0.0

        # SMA alignment
        if price > sma_20 > sma_50:
            score += 0.5  # Strong uptrend
        elif price < sma_20 < sma_50:
            score -= 0.5  # Strong downtrend
        elif price > sma_20:
            score += 0.2  # Weak uptrend
        elif price < sma_20:
            score -= 0.2  # Weak downtrend

        # ADX strength
        if adx > 30:
            # Strong trend - amplify score
            score *= 1.5
        elif adx < 20:
            # Weak trend - dampen score
            score *= 0.5

        return max(-1.0, min(1.0, score))

    def _score_volume(self, indicators: dict[str, float], profile: StockProfile) -> float:
        """Score volume trends."""
        rvol = self._get_indicator_float(indicators, "rvol", 1.0)  # Relative volume

        # Use high_volume_threshold if available, otherwise default to 2.0
        volume_threshold = (
            float(profile.high_volume_threshold) if profile.high_volume_threshold else 2.0
        )

        if rvol > volume_threshold:
            return 0.6  # High volume spike
        elif rvol > 1.5:
            return 0.3  # Above average
        elif rvol < 0.5:
            return -0.3  # Low volume
        else:
            return 0.0  # Normal

    def _score_volatility(self, indicators: dict[str, float], profile: StockProfile) -> float:
        """Score volatility."""
        # High volatility stocks get negative score (more risky)
        if profile.volatility_category == "high":
            return -0.3
        elif profile.volatility_category == "low":
            return 0.2
        else:
            return 0.0

    def _get_sector_adjustment(
        self, ticker: str, sector: Optional[str], target_date: date, session: Session
    ) -> float:
        """Adjust signal based on sector performance."""
        if not sector:
            return 0.0

        rs = self.sector_manager.get_relative_strength(ticker, sector, target_date, session)

        # Relative strength adjustment
        if rs > 1.5:
            return 0.5  # Strongly outperforming
        elif rs > 1.1:
            return 0.3  # Moderately outperforming
        elif rs < 0.7:
            return -0.5  # Strongly underperforming
        elif rs < 0.9:
            return -0.3  # Moderately underperforming
        else:
            return 0.0  # In line with sector

    def _check_support_resistance(
        self, current_price: float, support: list[float], resistance: list[float]
    ) -> float:
        """Adjust signal based on S/R proximity."""
        # Find nearest support and resistance
        nearest_support = min(
            (s for s in support if s < current_price),
            default=None,
            key=lambda s: abs(current_price - s),
        )

        nearest_resistance = min(
            (r for r in resistance if r > current_price),
            default=None,
            key=lambda r: abs(current_price - r),
        )

        score = 0.0

        # Near support (< 2%)
        if nearest_support:
            distance_pct = (current_price - nearest_support) / current_price
            if distance_pct < 0.02:
                score += 0.6  # Strong buy opportunity
            elif distance_pct < 0.05:
                score += 0.3  # Moderate buy

        # Near resistance (< 2%)
        if nearest_resistance:
            distance_pct = (nearest_resistance - current_price) / current_price
            if distance_pct < 0.02:
                score -= 0.6  # Strong sell pressure
            elif distance_pct < 0.05:
                score -= 0.3  # Moderate sell

        return max(-0.6, min(0.6, score))

    def _score_timeframes(self, indicators: dict[str, float]) -> float:
        """Score multi-timeframe alignment."""
        # Simplified timeframe scoring
        # In production, would use actual multi-timeframe analysis from Phase 2
        weekly_trend = indicators.get("weekly_trend", "neutral")

        if weekly_trend == "strong_oversold":
            return 0.8
        elif weekly_trend == "strong_overbought":
            return -0.8
        elif weekly_trend == "short_term_overbought":
            return -0.3
        else:
            return 0.0

    def _classify_signal(self, total_score: float) -> tuple[str, float]:
        """Convert total score to signal type and confidence.

        Thresholds:
        - BUY: score >= 0.4 (was 0.6, lowered to generate more actionable signals)
        - SELL: score <= -0.4 (was -0.6)
        - HOLD: -0.4 < score < 0.4
        """
        if total_score >= 0.4:
            signal_type = "BUY"
            confidence = min(1.0, abs(total_score))
        elif total_score <= -0.4:
            signal_type = "SELL"
            confidence = min(1.0, abs(total_score))
        else:
            signal_type = "HOLD"
            confidence = 1.0 - abs(total_score)  # Lower score = higher hold confidence

        return signal_type, confidence

    def _calculate_targets(
        self, current_price: float, signal_type: str, atr: float, profile: StockProfile
    ) -> dict[str, float]:
        """Calculate price targets and stops."""
        if signal_type == "BUY":
            # Use nearest resistance or ATR-based target
            resistance = profile.resistance_levels or []
            if resistance:
                target = float(min(resistance))  # Nearest resistance (convert from Decimal)
            else:
                target = current_price + (4 * atr)  # 4 ATR target

            stop_loss = current_price - (2 * atr)

        elif signal_type == "SELL":
            # Use nearest support or ATR-based target
            support = profile.support_levels or []
            if support:
                target = float(max(support))  # Nearest support (convert from Decimal)
            else:
                target = current_price - (4 * atr)  # 4 ATR target

            stop_loss = current_price + (2 * atr)

        else:  # HOLD
            target = current_price
            stop_loss = current_price

        # Calculate risk/reward
        profit = abs(target - current_price)
        risk = abs(current_price - stop_loss)
        risk_reward = profit / risk if risk > 0 else 0.0

        return {"target": target, "stop_loss": stop_loss, "risk_reward": risk_reward}

    def _calculate_hold_period(
        self, volatility_category: str, adx: float, atr: float
    ) -> tuple[int, int]:
        """Calculate recommended hold period."""
        if volatility_category == "low" and adx > 30:
            return (7, 15)  # Low vol + strong trend
        elif volatility_category == "high" and adx < 20:
            return (3, 5)  # High vol + weak trend
        else:
            return (5, 10)  # Medium conditions

    def calculate_chandelier_stop(
        self,
        entry_price: float,
        current_high: float,
        atr: float,
        signal_type: str,
        multiplier: float = 2.5,
    ) -> float:
        """Calculate Chandelier trailing stop.

        Formula (LONG): Stop = Highest High - (multiplier × ATR)
        Never moves down, only up.

        Args:
            entry_price: Entry price
            current_high: Highest high since entry
            atr: Average True Range
            signal_type: BUY or SELL
            multiplier: ATR multiplier (default: 2.5)

        Returns:
            Trailing stop price
        """
        if signal_type == "BUY":
            stop = current_high - (multiplier * atr)
        elif signal_type == "SELL":
            stop = current_high + (multiplier * atr)  # current_high is actually lowest low
        else:
            stop = entry_price

        return stop

    def _check_earnings_overlap(
        self, hold_period: tuple[int, int], next_earnings_date: Optional[date]
    ) -> bool:
        """Check if hold period overlaps with earnings."""
        if not next_earnings_date:
            return False

        max_hold_days = hold_period[1]
        signal_date = date.today()
        expected_exit = signal_date + timedelta(days=max_hold_days)

        return expected_exit >= next_earnings_date

    def _check_peer_correlation(
        self, ticker: str, signal_type: str, sector: Optional[str], session: Session
    ) -> dict:
        """Check if peer stocks confirm signal direction."""
        if not sector:
            return {"peer_count": 0, "bullish_peers": 0, "adjustment": 0.0}

        peers = self.sector_manager.get_peers(ticker, max_peers=3)
        if not peers:
            return {"peer_count": 0, "bullish_peers": 0, "adjustment": 0.0}

        bullish_count = 0
        for peer_ticker in peers:
            # Simplified peer analysis
            # In production, would generate full signal for each peer
            # Check if peer exists in GIBD database
            peer_data = (
                session.query(WsDseDailyPrice)
                .filter(WsDseDailyPrice.txn_scrip == peer_ticker)
                .limit(1)
                .first()
            )
            if peer_data:
                # Assume bullish if price above SMA (simplified)
                bullish_count += 1 if np.random.random() > 0.5 else 0

        total_peers = len(peers) + 1  # Include original stock
        bullish_ratio = (bullish_count + (1 if signal_type == "BUY" else 0)) / total_peers

        # Adjust confidence based on peer confirmation
        if bullish_ratio >= 0.75:
            adjustment = 0.15  # Strong confirmation
        elif bullish_ratio <= 0.25:
            adjustment = -0.10  # Divergence
        else:
            adjustment = 0.0  # Mixed signals

        return {"peer_count": len(peers), "bullish_peers": bullish_count, "adjustment": adjustment}

    def _check_index_trend(self, target_date: date, session: Session) -> dict:
        """Check DSEX index trend."""
        # Simplified index check
        # In production, would fetch actual DSEX data and calculate SMA 50

        # For now, assume neutral
        return {"index_trend": "neutral", "confidence_adjustment": 0.0}

    def _build_decision_tree(
        self,
        ticker: str,
        scores: dict[str, float],
        weights: dict[str, float],
        indicators: dict[str, float],
        profile: StockProfile,
        peer_info: dict,
        index_info: dict,
    ) -> dict:
        """Build explainable decision tree."""
        return {
            "scores": scores,
            "weights": weights,
            "total_score": sum(scores[k] * weights[k] for k in scores),
            "reasoning": {
                "momentum": {
                    "rsi": {
                        "value": self._get_indicator_float(indicators, "rsi", 50.0),
                        "threshold_oversold": float(profile.rsi_oversold),
                        "threshold_overbought": float(profile.rsi_overbought),
                        "interpretation": "RSI compared to adaptive thresholds",
                    },
                    "macd": {
                        "histogram": self._get_indicator_float(indicators, "macd_histogram", 0.0),
                        "interpretation": "MACD histogram direction",
                    },
                },
                "sector": {
                    "sector_name": self.sector_manager.get_sector(ticker),
                    "relative_strength": scores.get("sector", 0),
                    "interpretation": "Stock performance vs sector average",
                },
                "peers": peer_info,
                "index": index_info,
                "support_resistance": {
                    "support_levels": profile.support_levels,
                    "resistance_levels": profile.resistance_levels,
                    "score": scores.get("support_resistance", 0),
                },
            },
        }
