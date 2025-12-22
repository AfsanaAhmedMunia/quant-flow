"""Market Regime Detection for adaptive signal thresholds.

This module provides the MarketRegimeDetector class that classifies market
conditions into bull/bear/sideways/volatile regimes and adjusts signal
thresholds accordingly.

Phase 5 Optimization - EPIC 5.2: Market Regime Detection
"""

import logging
from dataclasses import dataclass, field
from datetime import date
from enum import Enum
from typing import Any

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


class RegimeType(Enum):
    """Market regime classifications."""

    BULL = "bull"
    BEAR = "bear"
    SIDEWAYS = "sideways"
    VOLATILE = "volatile"


class TrendDirection(Enum):
    """Trend direction classifications."""

    UPTREND = "uptrend"
    DOWNTREND = "downtrend"
    SIDEWAYS = "sideways"


class VolatilityLevel(Enum):
    """Volatility level classifications."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


@dataclass
class RegimeResult:
    """Result container for regime detection."""

    regime_date: date
    regime_type: RegimeType
    confidence: float  # 0.0 - 1.0

    # Component classifications
    trend_direction: TrendDirection
    volatility_level: VolatilityLevel

    # Raw metrics
    index_price: float | None = None
    index_sma_200: float | None = None
    atr_ratio: float | None = None
    adx_value: float | None = None

    # Sector breadth
    advancing_sectors: int = 0
    declining_sectors: int = 0
    breadth_ratio: float = 0.5

    # Threshold adjustments
    threshold_adjustments: dict[str, float] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            "regime_date": self.regime_date.isoformat(),
            "regime_type": self.regime_type.value,
            "confidence": self.confidence,
            "trend_direction": self.trend_direction.value,
            "volatility_level": self.volatility_level.value,
            "index_price": self.index_price,
            "index_sma_200": self.index_sma_200,
            "atr_ratio": self.atr_ratio,
            "adx_value": self.adx_value,
            "advancing_sectors": self.advancing_sectors,
            "declining_sectors": self.declining_sectors,
            "breadth_ratio": self.breadth_ratio,
            "threshold_adjustments": self.threshold_adjustments,
        }


class MarketRegimeDetector:
    """Detect and classify market regime for adaptive signal thresholds.

    The regime detector analyzes:
    1. DSEX Broad Index trend (vs SMA 200)
    2. Market volatility (ATR ratio)
    3. Trend strength (ADX)
    4. Sector breadth (advancing vs declining)

    Based on these factors, it classifies the market into one of four regimes:
    - BULL: Uptrend with low volatility
    - BEAR: Downtrend with low volatility
    - SIDEWAYS: No clear trend
    - VOLATILE: High volatility regardless of trend

    Usage:
        detector = MarketRegimeDetector()

        # Detect regime from index data
        regime = detector.detect_regime(
            index_data=dsex_data,  # DataFrame with OHLCV
            sector_data=sector_performance,  # Optional sector data
        )

        # Get adjusted thresholds
        adjusted = detector.get_adjusted_thresholds(regime)
    """

    # Trend thresholds (DSEX vs SMA 200)
    UPTREND_THRESHOLD = 1.05  # 5% above SMA 200
    DOWNTREND_THRESHOLD = 0.95  # 5% below SMA 200

    # Volatility thresholds (ATR / Price ratio)
    HIGH_VOLATILITY_THRESHOLD = 0.03  # 3%
    LOW_VOLATILITY_THRESHOLD = 0.015  # 1.5%

    # ADX thresholds for confidence
    STRONG_TREND_ADX = 40
    WEAK_TREND_ADX = 20

    # Signal threshold adjustment multipliers
    BULL_RSI_OVERBOUGHT_MULTIPLIER = 1.1  # Less strict (allow higher RSI)
    BULL_CONFIDENCE_BOOST = 0.1

    BEAR_RSI_OVERSOLD_MULTIPLIER = 0.9  # More strict (lower RSI required)
    BEAR_CONFIDENCE_PENALTY = 0.1

    VOLATILE_MIN_CONFIDENCE = 0.75
    VOLATILE_STOP_LOSS_MULTIPLIER = 1.5  # Wider stops

    def __init__(self, index_ticker: str = "DSEX"):
        """Initialize the regime detector.

        Args:
            index_ticker: Index ticker to use for regime detection (default: DSEX)
        """
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
        self.index_ticker = index_ticker

        # Cache for last detected regime
        self._last_regime: RegimeResult | None = None

        self.logger.info(f"MarketRegimeDetector initialized (index: {index_ticker})")

    def detect_regime(
        self,
        index_data: pd.DataFrame,
        sector_data: dict[str, float] | None = None,
        target_date: date | None = None,
    ) -> RegimeResult:
        """Detect current market regime from index and sector data.

        Args:
            index_data: DataFrame with OHLCV data for the index (200+ days)
                Required columns: date, open, high, low, close, volume
            sector_data: Optional dict mapping sector name to performance (%)
            target_date: Optional target date (default: latest in data)

        Returns:
            RegimeResult with regime classification and adjustments
        """
        self.logger.info("Detecting market regime")

        # Validate input
        if index_data is None or len(index_data) < 200:
            self.logger.warning("Insufficient index data, returning default SIDEWAYS regime")
            return self._create_default_regime(target_date or date.today())

        # Ensure data is sorted by date
        if "date" in index_data.columns:
            index_data = index_data.sort_values("date").reset_index(drop=True)
            regime_date = index_data["date"].iloc[-1]
        else:
            regime_date = target_date or date.today()

        # Extract price data
        closes = index_data["close"].values.astype(float)
        highs = index_data["high"].values.astype(float)
        lows = index_data["low"].values.astype(float)

        current_price = closes[-1]

        # Step 1: Classify trend direction
        trend, sma_200 = self._classify_trend(closes)

        # Step 2: Classify volatility
        volatility, atr_ratio = self._classify_volatility(highs, lows, closes)

        # Step 3: Calculate ADX for confidence
        adx = self._calculate_adx(highs, lows, closes)

        # Step 4: Calculate sector breadth
        advancing, declining, breadth_ratio = self._calculate_sector_breadth(sector_data)

        # Step 5: Determine regime type
        regime_type = self._determine_regime(trend, volatility)

        # Step 6: Calculate confidence
        confidence = self._calculate_confidence(adx, trend, volatility)

        # Step 7: Get threshold adjustments
        adjustments = self._get_threshold_adjustments(regime_type, confidence)

        # Create result
        result = RegimeResult(
            regime_date=regime_date,
            regime_type=regime_type,
            confidence=confidence,
            trend_direction=trend,
            volatility_level=volatility,
            index_price=current_price,
            index_sma_200=sma_200,
            atr_ratio=atr_ratio,
            adx_value=adx,
            advancing_sectors=advancing,
            declining_sectors=declining,
            breadth_ratio=breadth_ratio,
            threshold_adjustments=adjustments,
        )

        # Cache result
        self._last_regime = result

        self.logger.info(
            f"Regime detected: {regime_type.value} (confidence: {confidence:.2f}, "
            f"trend: {trend.value}, volatility: {volatility.value})"
        )

        return result

    def _classify_trend(self, closes: np.ndarray) -> tuple[TrendDirection, float]:
        """Classify trend direction based on DSEX vs SMA 200.

        Logic:
            - DSEX > SMA 200 * 1.05 → uptrend
            - DSEX < SMA 200 * 0.95 → downtrend
            - Otherwise → sideways

        Args:
            closes: Array of closing prices

        Returns:
            Tuple of (TrendDirection, SMA 200 value)
        """
        if len(closes) < 200:
            return TrendDirection.SIDEWAYS, closes[-1]

        sma_200 = np.mean(closes[-200:])
        current = closes[-1]

        if current > sma_200 * self.UPTREND_THRESHOLD:
            return TrendDirection.UPTREND, sma_200
        elif current < sma_200 * self.DOWNTREND_THRESHOLD:
            return TrendDirection.DOWNTREND, sma_200
        else:
            return TrendDirection.SIDEWAYS, sma_200

    def _classify_volatility(
        self, highs: np.ndarray, lows: np.ndarray, closes: np.ndarray
    ) -> tuple[VolatilityLevel, float]:
        """Classify volatility level based on ATR / price ratio.

        Logic:
            - ATR / price > 0.03 → high
            - ATR / price 0.015-0.03 → medium
            - ATR / price < 0.015 → low

        Args:
            highs: Array of high prices
            lows: Array of low prices
            closes: Array of closing prices

        Returns:
            Tuple of (VolatilityLevel, ATR ratio)
        """
        if len(closes) < 15:
            return VolatilityLevel.MEDIUM, 0.02

        # Calculate ATR (14-period)
        tr = []
        for i in range(1, min(15, len(closes))):
            high_low = highs[-i] - lows[-i]
            high_prev_close = abs(highs[-i] - closes[-i - 1])
            low_prev_close = abs(lows[-i] - closes[-i - 1])
            tr.append(max(high_low, high_prev_close, low_prev_close))

        atr = np.mean(tr) if tr else (highs[-1] - lows[-1])
        current_price = closes[-1]

        atr_ratio = atr / current_price if current_price > 0 else 0.02

        if atr_ratio > self.HIGH_VOLATILITY_THRESHOLD:
            return VolatilityLevel.HIGH, atr_ratio
        elif atr_ratio < self.LOW_VOLATILITY_THRESHOLD:
            return VolatilityLevel.LOW, atr_ratio
        else:
            return VolatilityLevel.MEDIUM, atr_ratio

    def _calculate_adx(
        self, highs: np.ndarray, lows: np.ndarray, closes: np.ndarray, period: int = 14
    ) -> float:
        """Calculate ADX (Average Directional Index) for trend strength.

        Args:
            highs: Array of high prices
            lows: Array of low prices
            closes: Array of closing prices
            period: ADX period (default: 14)

        Returns:
            ADX value (0-100)
        """
        if len(closes) < period + 1:
            return 25.0  # Default medium strength

        # Calculate +DM and -DM
        plus_dm = []
        minus_dm = []
        tr = []

        for i in range(1, len(closes)):
            high_diff = highs[i] - highs[i - 1]
            low_diff = lows[i - 1] - lows[i]

            if high_diff > low_diff and high_diff > 0:
                plus_dm.append(high_diff)
            else:
                plus_dm.append(0)

            if low_diff > high_diff and low_diff > 0:
                minus_dm.append(low_diff)
            else:
                minus_dm.append(0)

            # True Range
            high_low = highs[i] - lows[i]
            high_prev_close = abs(highs[i] - closes[i - 1])
            low_prev_close = abs(lows[i] - closes[i - 1])
            tr.append(max(high_low, high_prev_close, low_prev_close))

        # Smooth with Wilder's method
        def smooth(values: list, n: int) -> list:
            result = []
            if len(values) < n:
                return values
            first_sum = sum(values[:n])
            result.append(first_sum)
            for i in range(n, len(values)):
                result.append(result[-1] - result[-1] / n + values[i])
            return result

        atr_smooth = smooth(tr, period)
        plus_dm_smooth = smooth(plus_dm, period)
        minus_dm_smooth = smooth(minus_dm, period)

        if not atr_smooth or not plus_dm_smooth or not minus_dm_smooth:
            return 25.0

        # Calculate +DI and -DI
        plus_di = []
        minus_di = []
        for i in range(min(len(plus_dm_smooth), len(minus_dm_smooth), len(atr_smooth))):
            if atr_smooth[i] > 0:
                plus_di.append(100 * plus_dm_smooth[i] / atr_smooth[i])
                minus_di.append(100 * minus_dm_smooth[i] / atr_smooth[i])

        if not plus_di or not minus_di:
            return 25.0

        # Calculate DX
        dx = []
        for i in range(len(plus_di)):
            di_sum = plus_di[i] + minus_di[i]
            if di_sum > 0:
                dx.append(100 * abs(plus_di[i] - minus_di[i]) / di_sum)

        if len(dx) < period:
            return np.mean(dx) if dx else 25.0

        # ADX is smoothed DX
        adx = np.mean(dx[-period:])
        return float(adx)

    def _calculate_sector_breadth(
        self, sector_data: dict[str, float] | None
    ) -> tuple[int, int, float]:
        """Calculate sector breadth (advancing vs declining).

        Args:
            sector_data: Dict mapping sector name to performance (%)

        Returns:
            Tuple of (advancing_count, declining_count, breadth_ratio)
        """
        if not sector_data:
            return 0, 0, 0.5

        advancing = sum(1 for perf in sector_data.values() if perf > 0)
        declining = sum(1 for perf in sector_data.values() if perf < 0)
        total = advancing + declining

        breadth_ratio = advancing / total if total > 0 else 0.5

        return advancing, declining, breadth_ratio

    def _determine_regime(self, trend: TrendDirection, volatility: VolatilityLevel) -> RegimeType:
        """Determine regime type from trend and volatility.

        Logic:
            - High volatility → VOLATILE (regardless of trend)
            - Uptrend + low/medium volatility → BULL
            - Downtrend + low/medium volatility → BEAR
            - Sideways trend → SIDEWAYS

        Args:
            trend: Trend direction classification
            volatility: Volatility level classification

        Returns:
            RegimeType
        """
        # High volatility overrides other factors
        if volatility == VolatilityLevel.HIGH:
            return RegimeType.VOLATILE

        # Trend-based regime
        if trend == TrendDirection.UPTREND:
            return RegimeType.BULL
        elif trend == TrendDirection.DOWNTREND:
            return RegimeType.BEAR
        else:
            return RegimeType.SIDEWAYS

    def _calculate_confidence(
        self,
        adx: float,
        trend: TrendDirection,
        volatility: VolatilityLevel,
    ) -> float:
        """Calculate regime confidence based on ADX and clarity.

        Confidence factors:
            - ADX 20-40 → higher confidence (clear trend)
            - ADX < 20 → lower confidence (weak trend)
            - ADX > 40 → medium confidence (potentially overextended)
            - Volatility → reduces confidence slightly

        Args:
            adx: ADX value
            trend: Trend direction
            volatility: Volatility level

        Returns:
            Confidence score (0.0 - 1.0)
        """
        # Base confidence from ADX
        if self.WEAK_TREND_ADX <= adx <= self.STRONG_TREND_ADX:
            base_confidence = 0.7 + (adx - self.WEAK_TREND_ADX) / 100
        elif adx < self.WEAK_TREND_ADX:
            base_confidence = 0.4 + adx / 50
        else:
            # Very strong trend - slightly lower confidence (overextended risk)
            base_confidence = 0.8 - (adx - self.STRONG_TREND_ADX) / 200

        # Adjust for volatility
        volatility_adjustment = {
            VolatilityLevel.LOW: 0.05,
            VolatilityLevel.MEDIUM: 0.0,
            VolatilityLevel.HIGH: -0.1,
        }
        base_confidence += volatility_adjustment[volatility]

        # Adjust for sideways (less confident)
        if trend == TrendDirection.SIDEWAYS:
            base_confidence -= 0.1

        # Clamp to 0.0 - 1.0
        return max(0.0, min(1.0, base_confidence))

    def _get_threshold_adjustments(self, regime: RegimeType, confidence: float) -> dict[str, float]:
        """Get signal threshold adjustments for current regime.

        Bull Market:
            - RSI overbought × 1.1 (less strict)
            - Confidence boost +0.1

        Bear Market:
            - RSI oversold × 0.9 (more strict)
            - Confidence penalty -0.1

        Volatile:
            - Min confidence threshold: 0.75
            - Stop loss × 1.5 (wider)

        Sideways:
            - RSI thresholds unchanged
            - Volume confirmation required

        Args:
            regime: Regime type
            confidence: Regime detection confidence

        Returns:
            Dict of adjustment multipliers and values
        """
        adjustments: dict[str, float] = {
            "rsi_overbought_multiplier": 1.0,
            "rsi_oversold_multiplier": 1.0,
            "confidence_adjustment": 0.0,
            "stop_loss_multiplier": 1.0,
            "min_confidence_threshold": 0.6,
            "volume_confirmation_required": 0.0,
        }

        if regime == RegimeType.BULL:
            adjustments["rsi_overbought_multiplier"] = self.BULL_RSI_OVERBOUGHT_MULTIPLIER
            adjustments["confidence_adjustment"] = self.BULL_CONFIDENCE_BOOST

        elif regime == RegimeType.BEAR:
            adjustments["rsi_oversold_multiplier"] = self.BEAR_RSI_OVERSOLD_MULTIPLIER
            adjustments["confidence_adjustment"] = -self.BEAR_CONFIDENCE_PENALTY

        elif regime == RegimeType.VOLATILE:
            adjustments["min_confidence_threshold"] = self.VOLATILE_MIN_CONFIDENCE
            adjustments["stop_loss_multiplier"] = self.VOLATILE_STOP_LOSS_MULTIPLIER

        elif regime == RegimeType.SIDEWAYS:
            adjustments["volume_confirmation_required"] = 1.0

        return adjustments

    def _create_default_regime(self, target_date: date) -> RegimeResult:
        """Create a default SIDEWAYS regime when data is insufficient."""
        return RegimeResult(
            regime_date=target_date,
            regime_type=RegimeType.SIDEWAYS,
            confidence=0.5,
            trend_direction=TrendDirection.SIDEWAYS,
            volatility_level=VolatilityLevel.MEDIUM,
            threshold_adjustments=self._get_threshold_adjustments(RegimeType.SIDEWAYS, 0.5),
        )

    def get_adjusted_thresholds(
        self, regime: RegimeResult, base_thresholds: dict[str, float] | None = None
    ) -> dict[str, float]:
        """Apply regime adjustments to base signal thresholds.

        Args:
            regime: Current regime result
            base_thresholds: Base thresholds to adjust. If None, uses defaults.

        Returns:
            Dict with adjusted threshold values
        """
        if base_thresholds is None:
            base_thresholds = {
                "rsi_overbought": 70.0,
                "rsi_oversold": 30.0,
                "min_confidence": 0.6,
                "stop_loss_atr_multiplier": 2.0,
            }

        adjustments = regime.threshold_adjustments

        return {
            "rsi_overbought": base_thresholds.get("rsi_overbought", 70.0)
            * adjustments.get("rsi_overbought_multiplier", 1.0),
            "rsi_oversold": base_thresholds.get("rsi_oversold", 30.0)
            * adjustments.get("rsi_oversold_multiplier", 1.0),
            "min_confidence": max(
                base_thresholds.get("min_confidence", 0.6),
                adjustments.get("min_confidence_threshold", 0.6),
            ),
            "confidence_boost": adjustments.get("confidence_adjustment", 0.0),
            "stop_loss_atr_multiplier": base_thresholds.get("stop_loss_atr_multiplier", 2.0)
            * adjustments.get("stop_loss_multiplier", 1.0),
            "require_volume_confirmation": adjustments.get("volume_confirmation_required", 0.0) > 0,
        }

    def get_last_regime(self) -> RegimeResult | None:
        """Get the last detected regime from cache."""
        return self._last_regime

    def clear_cache(self):
        """Clear cached regime data."""
        self._last_regime = None
        self.logger.info("Regime cache cleared")
