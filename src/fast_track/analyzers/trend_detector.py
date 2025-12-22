"""Trend detector for identifying patterns in indicator time-series.

This module provides the TrendDetector class for detecting trends and patterns
such as RSI reversals, Bollinger Band squeezes, volume trends, MACD divergences,
and stochastic crossovers.
"""

import logging

import numpy as np

logger = logging.getLogger(__name__)


class TrendDetector:
    """Detect trends and patterns in indicator time-series.

    This detector analyzes various technical indicators to identify trading
    patterns and trend reversals with confidence scoring.

    Supported Detection Methods:
    - RSI reversal detection
    - Bollinger Band squeeze/expansion detection
    - Volume trend analysis
    - MACD convergence/divergence detection
    - Stochastic crossover detection
    """

    def __init__(self):
        """Initialize the trend detector."""
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")

    def detect_all(self, indicators: dict, price_data: dict) -> dict:
        """Detect all available trends and patterns.

        Orchestrates all detection methods and returns comprehensive trend analysis.

        Args:
            indicators: Dictionary containing calculated indicators:
                       {
                           'rsi': [list of RSI values],
                           'rsi_5d': float,
                           'rsi_20d': float,
                           'bb_upper': [upper band array],
                           'bb_lower': [lower band array],
                           'volume': [volume array],
                           'macd': [MACD values],
                           'macd_signal': [signal line],
                           'macd_histogram': [histogram],
                           'stoch_k': [%K values],
                           'stoch_d': [%D values]
                       }
            price_data: Dictionary containing price information:
                       {
                           'close': [close prices],
                           'current_price': float
                       }

        Returns:
            Dictionary with detected trends:
            {
                'rsi_reversal': {...},
                'bb_squeeze': {...},
                'volume_trend': {...},
                'macd_divergence': {...},
                'stochastic_pattern': {...},
                'overall_signal': str  # 'bullish', 'bearish', 'neutral'
            }
        """
        self.logger.info("Starting comprehensive trend detection")

        trends = {}

        # Detect RSI reversal
        if "rsi" in indicators and indicators["rsi"] is not None:
            try:
                trends["rsi_reversal"] = self.detect_rsi_reversal(indicators["rsi"])
            except Exception as e:
                self.logger.error(f"RSI reversal detection failed: {str(e)}")
                trends["rsi_reversal"] = {"error": str(e), "detected": False}

        # Detect Bollinger Band squeeze
        if (
            "bb_upper" in indicators
            and "bb_lower" in indicators
            and indicators["bb_upper"] is not None
            and indicators["bb_lower"] is not None
        ):
            try:
                trends["bb_squeeze"] = self.detect_bb_squeeze(
                    indicators["bb_upper"], indicators["bb_lower"]
                )
            except Exception as e:
                self.logger.error(f"BB squeeze detection failed: {str(e)}")
                trends["bb_squeeze"] = {"error": str(e), "detected": False}

        # Detect volume trend
        if "volume" in indicators and indicators["volume"] is not None:
            try:
                trends["volume_trend"] = self.detect_volume_trend(indicators["volume"])
            except Exception as e:
                self.logger.error(f"Volume trend detection failed: {str(e)}")
                trends["volume_trend"] = {"error": str(e), "detected": False}

        # Detect MACD divergence
        if (
            "macd" in indicators
            and "close" in price_data
            and indicators["macd"] is not None
            and price_data["close"] is not None
        ):
            try:
                trends["macd_divergence"] = self.detect_macd_divergence(
                    indicators["macd"], price_data["close"]
                )
            except Exception as e:
                self.logger.error(f"MACD divergence detection failed: {str(e)}")
                trends["macd_divergence"] = {"error": str(e), "detected": False}

        # Detect stochastic patterns
        if (
            "stoch_k" in indicators
            and "stoch_d" in indicators
            and indicators["stoch_k"] is not None
            and indicators["stoch_d"] is not None
        ):
            try:
                trends["stochastic_pattern"] = self.detect_stochastic_pattern(
                    indicators["stoch_k"], indicators["stoch_d"]
                )
            except Exception as e:
                self.logger.error(f"Stochastic pattern detection failed: {str(e)}")
                trends["stochastic_pattern"] = {"error": str(e), "detected": False}

        self.logger.info(f"Trend detection complete: {len(trends)} patterns analyzed")

        return trends

    def detect_rsi_reversal(self, rsi_series: list) -> dict:
        """Detect if RSI has peaked and is reversing.

        Identifies RSI reversal signals where the indicator has topped
        and is now declining.

        Args:
            rsi_series: List of RSI values in chronological order

        Returns:
            Dictionary with reversal info:
            {
                'detected': bool,
                'peak_value': float,
                'peak_index': int,
                'current_slope': float,
                'confidence': float (0-1),
                'signal': str  # 'strong_reversal', 'weak_reversal', 'no_reversal'
            }
        """
        if not rsi_series or len(rsi_series) < 10:
            return {
                "detected": False,
                "reason": "Insufficient data (< 10 periods)",
            }

        rsi_array = np.array(rsi_series, dtype=np.float64)
        recent_window = rsi_array[-10:]

        # Find peak in recent window
        peak_idx = np.argmax(recent_window)
        peak_value = float(recent_window[peak_idx])

        # Check if peak is in the past (not at the end)
        if peak_idx == len(recent_window) - 1:
            return {
                "detected": False,
                "reason": "Peak is at current position (not reversal)",
            }

        # Calculate slope after peak
        after_peak = recent_window[peak_idx + 1 :]
        if len(after_peak) < 2:
            return {
                "detected": False,
                "reason": "Not enough data after peak for trend analysis",
            }

        # Linear regression slope
        x = np.arange(len(after_peak))
        slope = np.polyfit(x, after_peak, 1)[0]

        # Confidence: absolute slope normalized to [0, 1]
        confidence = min(abs(slope) / 5.0, 1.0)

        # Determine signal strength
        if slope < -0.5:
            signal = "strong_reversal" if confidence > 0.6 else "weak_reversal"
            detected = True
        else:
            signal = "no_reversal"
            detected = False

        result = {
            "detected": detected,
            "peak_value": peak_value,
            "peak_index": peak_idx,
            "current_slope": slope,
            "confidence": float(confidence),
            "signal": signal,
        }

        self.logger.debug(f"RSI reversal detection: {result}")
        return result

    def detect_bb_squeeze(self, bb_upper: list | np.ndarray, bb_lower: list | np.ndarray) -> dict:
        """Detect Bollinger Band squeeze and expansion.

        Identifies periods where bands are compressed (squeeze) or expanding,
        which can indicate upcoming volatility breakouts.

        Args:
            bb_upper: List/array of upper Bollinger Band values
            bb_lower: List/array of lower Bollinger Band values

        Returns:
            Dictionary with squeeze info:
            {
                'detected': bool,
                'pattern': str,  # 'squeeze_ongoing', 'expansion_after_squeeze', 'normal'
                'squeeze_duration': int,
                'expansion_strength': float,
                'breakout_likely': bool,
                'confidence': float
            }
        """
        if not bb_upper or not bb_lower or len(bb_upper) < 20 or len(bb_lower) < 20:
            return {"detected": False, "reason": "Insufficient data (< 20 periods)"}

        bb_upper_arr = np.array(bb_upper, dtype=np.float64)
        bb_lower_arr = np.array(bb_lower, dtype=np.float64)

        # Calculate bandwidth
        bandwidth = bb_upper_arr - bb_lower_arr

        # Get last 20 periods
        recent_bw = bandwidth[-20:]

        # Find squeeze point (minimum bandwidth)
        min_bw = float(np.min(recent_bw))
        min_idx = int(np.argmin(recent_bw))

        # Current bandwidth and average
        current_bw = float(recent_bw[-1])
        avg_bw = float(np.mean(recent_bw))

        # Detect squeeze vs expansion
        if current_bw < avg_bw * 0.7:
            pattern = "squeeze_ongoing"
            squeeze_duration = len(recent_bw) - min_idx
            expansion_strength = 1.0
            breakout_likely = False
            confidence = 0.7
            detected = True
        elif current_bw > min_bw * 1.5:
            pattern = "expansion_after_squeeze"
            squeeze_duration = min_idx
            expansion_strength = current_bw / min_bw if min_bw > 0 else 1.0
            breakout_likely = expansion_strength > 2.0
            confidence = min(expansion_strength / 3.0, 1.0)
            detected = True
        else:
            pattern = "normal"
            squeeze_duration = 0
            expansion_strength = 1.0
            breakout_likely = False
            confidence = 0.3
            detected = False

        result = {
            "detected": detected,
            "pattern": pattern,
            "squeeze_duration": squeeze_duration,
            "expansion_strength": float(expansion_strength),
            "breakout_likely": breakout_likely,
            "confidence": float(confidence),
        }

        self.logger.debug(f"BB squeeze detection: {result}")
        return result

    def detect_volume_trend(self, volume_series: list | np.ndarray) -> dict:
        """Detect volume trend (spike, increasing, decreasing, or stable).

        Analyzes volume patterns to identify significant changes that may
        confirm price movements or indicate potential reversals.

        Args:
            volume_series: List/array of volume values

        Returns:
            Dictionary with volume trend info:
            {
                'detected': bool,
                'trend': str,  # 'spike', 'increasing', 'decreasing', 'stable'
                'spike_detected': bool,
                'spike_magnitude': float,
                'rate': float,
                'significance': str,  # 'critical', 'high', 'medium', 'low'
                'confidence': float
            }
        """
        if not volume_series or len(volume_series) < 5:
            return {"detected": False, "reason": "Insufficient data (< 5 periods)"}

        volume_arr = np.array(volume_series, dtype=np.float64)
        recent_vol = volume_arr[-5:]

        current_vol = float(recent_vol[-1])
        avg_vol = float(np.mean(volume_arr[-20:]))
        recent_avg = float(np.mean(recent_vol[:-1]))

        # Check for spike
        spike_ratio = current_vol / avg_vol if avg_vol > 0 else 1.0
        spike_detected = spike_ratio > 3.0

        if spike_detected:
            trend = "spike"
            rate = (current_vol - avg_vol) / avg_vol if avg_vol > 0 else 0
            significance = "critical"
            confidence = min(spike_ratio / 5.0, 1.0)
            detected = True
        else:
            # Calculate trend: linear regression on last 10 periods
            if len(volume_arr) >= 10:
                vol_10 = volume_arr[-10:]
                x = np.arange(len(vol_10))
                slope = np.polyfit(x, vol_10, 1)[0]
                rate = slope / avg_vol if avg_vol > 0 else 0
            else:
                rate = (current_vol - recent_avg) / recent_avg if recent_avg > 0 else 0

            # Classify trend
            if rate > 0.1:  # >10% increase
                trend = "increasing"
                significance = "high" if rate > 0.15 else "medium"
                confidence = min(rate, 1.0)
                detected = True
            elif rate < -0.05:  # <-5% decrease
                trend = "decreasing"
                significance = "medium"
                confidence = min(abs(rate), 1.0)
                detected = False
            else:
                trend = "stable"
                significance = "low"
                confidence = 0.3
                detected = False

        result = {
            "detected": detected,
            "trend": trend,
            "spike_detected": spike_detected,
            "spike_magnitude": float(spike_ratio),
            "rate": float(rate),
            "significance": significance,
            "confidence": float(confidence),
        }

        self.logger.debug(f"Volume trend detection: {result}")
        return result

    def detect_macd_divergence(
        self, macd_series: list | np.ndarray, price_series: list | np.ndarray
    ) -> dict:
        """Detect MACD convergence/divergence with price.

        Identifies divergences between price movement and MACD indicator,
        which can signal potential reversals.

        Args:
            macd_series: List/array of MACD values
            price_series: List/array of closing prices

        Returns:
            Dictionary with divergence info:
            {
                'detected': bool,
                'divergence_type': str,  # 'bullish', 'bearish', 'none'
                'confidence': float,
                'strength': float
            }
        """
        if not macd_series or not price_series or len(macd_series) < 10 or len(price_series) < 10:
            return {
                "detected": False,
                "reason": "Insufficient data (< 10 periods)",
            }

        macd_arr = np.array(macd_series, dtype=np.float64)
        price_arr = np.array(price_series, dtype=np.float64)

        # Use last 10 periods
        macd_10 = macd_arr[-10:]
        price_10 = price_arr[-10:]

        # Calculate slopes
        x = np.arange(len(macd_10))
        macd_slope = np.polyfit(x, macd_10, 1)[0]
        price_slope = np.polyfit(x, price_10, 1)[0]

        # Detect divergence
        # Bullish divergence: price declining, MACD increasing
        if price_slope < 0 and macd_slope > 0:
            divergence_type = "bullish"
            detected = True
            strength = abs(macd_slope) / max(abs(price_slope), 0.1)
            confidence = min(strength / 2.0, 1.0)
        # Bearish divergence: price increasing, MACD declining
        elif price_slope > 0 and macd_slope < 0:
            divergence_type = "bearish"
            detected = True
            strength = abs(macd_slope) / max(abs(price_slope), 0.1)
            confidence = min(strength / 2.0, 1.0)
        else:
            divergence_type = "none"
            detected = False
            strength = 0.0
            confidence = 0.0

        result = {
            "detected": detected,
            "divergence_type": divergence_type,
            "confidence": float(confidence),
            "strength": float(strength),
        }

        self.logger.debug(f"MACD divergence detection: {result}")
        return result

    def detect_stochastic_pattern(
        self, stoch_k: list | np.ndarray, stoch_d: list | np.ndarray
    ) -> dict:
        """Detect stochastic crossover patterns.

        Identifies %K crossing %D in oversold/overbought zones which can
        signal potential trend changes.

        Args:
            stoch_k: List/array of %K values
            stoch_d: List/array of %D values

        Returns:
            Dictionary with crossover info:
            {
                'detected': bool,
                'crossover_type': str,  # 'oversold_bullish', 'overbought_bearish', 'none'
                'crossover_level': float,
                'confidence': float
            }
        """
        if not stoch_k or not stoch_d or len(stoch_k) < 3 or len(stoch_d) < 3:
            return {
                "detected": False,
                "reason": "Insufficient data (< 3 periods)",
            }

        k_arr = np.array(stoch_k, dtype=np.float64)
        d_arr = np.array(stoch_d, dtype=np.float64)

        # Get last 3 values to detect crossover
        k_recent = k_arr[-3:]
        d_recent = d_arr[-3:]

        # Current values
        k_curr = float(k_recent[-1])
        d_curr = float(d_recent[-1])
        k_prev = float(k_recent[-2])
        d_prev = float(d_recent[-2])

        # Detect crossover
        k_crossed_d = (k_prev <= d_prev) and (k_curr > d_curr)  # Bullish crossover
        d_crossed_k = (d_prev <= k_prev) and (d_curr > k_curr)  # Bearish crossover

        if k_crossed_d and k_curr < 20:
            # Oversold bullish crossover
            crossover_type = "oversold_bullish"
            crossover_level = float(k_curr)
            detected = True
            confidence = min((20.0 - k_curr) / 20.0, 1.0)
        elif d_crossed_k and k_curr > 80:
            # Overbought bearish crossover
            crossover_type = "overbought_bearish"
            crossover_level = float(k_curr)
            detected = True
            confidence = min((k_curr - 80.0) / 20.0, 1.0)
        else:
            crossover_type = "none"
            crossover_level = float(k_curr)
            detected = False
            confidence = 0.0

        result = {
            "detected": detected,
            "crossover_type": crossover_type,
            "crossover_level": crossover_level,
            "confidence": float(confidence),
        }

        self.logger.debug(f"Stochastic pattern detection: {result}")
        return result
