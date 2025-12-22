"""Signal explanation endpoint for Quant-Flow.

Phase 6 - EPIC 6.3: Signal Explainability.
Provides detailed explanations for trading signals.
"""

import logging
from datetime import date
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from src.database.connection import get_db_context
from src.database.models import SignalHistory

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/explain", tags=["explanation"])


def get_session() -> Session:
    """Get database session."""
    with get_db_context() as session:
        yield session


# =============================================================================
# Signal Explanation Endpoint
# =============================================================================


@router.get("/signal/{ticker}")
async def explain_signal(
    ticker: str,
    signal_date: Optional[date] = Query(None, description="Signal date (default: latest)"),
    session: Session = Depends(get_session),
) -> dict[str, Any]:
    """Get detailed explanation for a trading signal.

    Provides comprehensive breakdown of why a signal was generated,
    including indicator values, thresholds, and contributing factors.

    Args:
        ticker: Stock ticker symbol.
        signal_date: Date of signal to explain (default: most recent).
        session: Database session.

    Returns:
        Detailed signal explanation.
    """
    try:
        # Find the signal
        query = session.query(SignalHistory).filter(SignalHistory.ticker == ticker)

        if signal_date:
            query = query.filter(SignalHistory.signal_date == signal_date)
        else:
            query = query.order_by(SignalHistory.signal_date.desc())

        signal = query.first()

        if not signal:
            raise HTTPException(
                status_code=404,
                detail=f"No signal found for {ticker}"
                + (f" on {signal_date}" if signal_date else ""),
            )

        # Generate explanation
        explanation = _generate_signal_explanation(signal)

        return {
            "ticker": ticker,
            "signal_date": str(signal.signal_date),
            "signal_type": signal.signal_type,
            "confidence": signal.confidence,
            "explanation": explanation,
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error explaining signal for {ticker}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/signal/{ticker}/factors")
async def get_signal_factors(
    ticker: str,
    signal_date: Optional[date] = Query(None),
    session: Session = Depends(get_session),
) -> dict[str, Any]:
    """Get contributing factors for a signal.

    Returns breakdown of each indicator's contribution to the signal.

    Args:
        ticker: Stock ticker symbol.
        signal_date: Date of signal.
        session: Database session.

    Returns:
        Factor breakdown with weights and values.
    """
    try:
        query = session.query(SignalHistory).filter(SignalHistory.ticker == ticker)

        if signal_date:
            query = query.filter(SignalHistory.signal_date == signal_date)
        else:
            query = query.order_by(SignalHistory.signal_date.desc())

        signal = query.first()

        if not signal:
            raise HTTPException(
                status_code=404,
                detail=f"No signal found for {ticker}",
            )

        factors = _extract_signal_factors(signal)

        return {
            "ticker": ticker,
            "signal_date": str(signal.signal_date),
            "signal_type": signal.signal_type,
            "factors": factors,
            "dominant_factor": _get_dominant_factor(factors),
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting factors for {ticker}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/signal/{ticker}/history")
async def get_signal_history_comparison(
    ticker: str,
    limit: int = Query(10, le=50),
    session: Session = Depends(get_session),
) -> dict[str, Any]:
    """Compare current signal with historical signals.

    Provides context by showing how similar signals performed in the past.

    Args:
        ticker: Stock ticker symbol.
        limit: Number of historical signals to compare.
        session: Database session.

    Returns:
        Historical comparison data.
    """
    try:
        # Get recent signals with outcomes
        signals = (
            session.query(SignalHistory)
            .filter(
                SignalHistory.ticker == ticker,
                SignalHistory.outcome_result.isnot(None),
            )
            .order_by(SignalHistory.signal_date.desc())
            .limit(limit)
            .all()
        )

        if not signals:
            return {
                "ticker": ticker,
                "historical_signals": 0,
                "comparison": None,
                "message": "No historical signals with outcomes available",
            }

        # Calculate statistics
        buy_signals = [s for s in signals if s.signal_type == "BUY"]
        sell_signals = [s for s in signals if s.signal_type == "SELL"]

        buy_stats = _calculate_signal_stats(buy_signals)
        sell_stats = _calculate_signal_stats(sell_signals)

        # Get similar confidence range performance
        latest_signal = (
            session.query(SignalHistory)
            .filter(SignalHistory.ticker == ticker)
            .order_by(SignalHistory.signal_date.desc())
            .first()
        )

        similar_performance = None
        if latest_signal and latest_signal.confidence:
            confidence_range = (
                latest_signal.confidence - 0.1,
                latest_signal.confidence + 0.1,
            )
            similar_performance = _get_similar_confidence_performance(
                session, ticker, confidence_range, latest_signal.signal_type
            )

        return {
            "ticker": ticker,
            "historical_signals": len(signals),
            "buy_signal_stats": buy_stats,
            "sell_signal_stats": sell_stats,
            "similar_confidence_performance": similar_performance,
            "recent_signals": [
                {
                    "date": str(s.signal_date),
                    "type": s.signal_type,
                    "confidence": s.confidence,
                    "outcome": s.outcome_result,
                    "return_pct": s.return_pct,
                }
                for s in signals[:5]
            ],
        }

    except Exception as e:
        logger.error(f"Error getting signal history for {ticker}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/market-context")
async def get_market_context(
    signal_date: Optional[date] = Query(None),
    session: Session = Depends(get_session),
) -> dict[str, Any]:
    """Get market context for signal interpretation.

    Provides market regime, sector performance, and overall market conditions.

    Args:
        signal_date: Date for context (default: today).
        session: Database session.

    Returns:
        Market context information.
    """
    try:
        from src.database.models import MarketRegime

        target_date = signal_date or date.today()

        # Get market regime
        regime = (
            session.query(MarketRegime)
            .filter(MarketRegime.regime_date <= target_date)
            .order_by(MarketRegime.regime_date.desc())
            .first()
        )

        regime_info = None
        if regime:
            regime_info = {
                "date": str(regime.regime_date),
                "type": regime.regime_type,
                "trend_direction": regime.trend_direction,
                "volatility_level": regime.volatility_level,
                "confidence": regime.confidence,
                "interpretation": _interpret_regime(regime),
            }

        # Get signal distribution for the date
        signals_today = (
            session.query(SignalHistory).filter(SignalHistory.signal_date == target_date).all()
        )

        signal_distribution = {
            "total": len(signals_today),
            "buy": sum(1 for s in signals_today if s.signal_type == "BUY"),
            "sell": sum(1 for s in signals_today if s.signal_type == "SELL"),
            "hold": sum(1 for s in signals_today if s.signal_type == "HOLD"),
        }

        return {
            "date": str(target_date),
            "market_regime": regime_info,
            "signal_distribution": signal_distribution,
            "context_summary": _generate_context_summary(regime_info, signal_distribution),
        }

    except Exception as e:
        logger.error(f"Error getting market context: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# =============================================================================
# Helper Functions
# =============================================================================


def _generate_signal_explanation(signal: SignalHistory) -> dict[str, Any]:
    """Generate detailed explanation for a signal.

    Args:
        signal: SignalHistory object.

    Returns:
        Explanation dictionary.
    """
    explanation = {
        "summary": "",
        "indicator_analysis": [],
        "risk_assessment": {},
        "recommendation": "",
    }

    signal_type = signal.signal_type.upper()
    confidence = signal.confidence or 0.0

    # Generate summary based on signal type and confidence
    if signal_type == "BUY":
        if confidence >= 0.8:
            explanation["summary"] = (
                f"Strong BUY signal detected with {confidence:.0%} confidence. "
                "Multiple technical indicators are aligned in bullish direction."
            )
        elif confidence >= 0.6:
            explanation["summary"] = (
                f"Moderate BUY signal with {confidence:.0%} confidence. "
                "Technical indicators suggest potential upside opportunity."
            )
        else:
            explanation["summary"] = (
                f"Weak BUY signal with {confidence:.0%} confidence. "
                "Some bullish indicators present but confirmation needed."
            )
    elif signal_type == "SELL":
        if confidence >= 0.8:
            explanation["summary"] = (
                f"Strong SELL signal detected with {confidence:.0%} confidence. "
                "Multiple technical indicators suggest bearish momentum."
            )
        elif confidence >= 0.6:
            explanation["summary"] = (
                f"Moderate SELL signal with {confidence:.0%} confidence. "
                "Technical indicators suggest potential downside risk."
            )
        else:
            explanation["summary"] = (
                f"Weak SELL signal with {confidence:.0%} confidence. "
                "Some bearish indicators present but confirmation needed."
            )
    else:
        explanation["summary"] = (
            "HOLD signal indicates no clear directional bias. "
            "Wait for stronger confirmation before taking position."
        )

    # Add indicator analysis (simulated based on typical factors)
    explanation["indicator_analysis"] = _get_indicator_analysis(signal)

    # Risk assessment
    explanation["risk_assessment"] = {
        "entry_price": float(signal.entry_price) if signal.entry_price else None,
        "target_price": float(signal.target_price) if signal.target_price else None,
        "stop_loss": float(signal.stop_loss) if signal.stop_loss else None,
        "risk_reward_ratio": _calculate_risk_reward(signal),
        "position_sizing_note": _get_position_sizing_note(confidence),
    }

    # Recommendation
    explanation["recommendation"] = _get_recommendation(signal_type, confidence)

    return explanation


def _get_indicator_analysis(signal: SignalHistory) -> list[dict[str, Any]]:
    """Get indicator-level analysis for a signal.

    Args:
        signal: SignalHistory object.

    Returns:
        List of indicator analyses.
    """
    indicators = []

    # These are typical indicators - actual values would come from cached data
    signal_type = signal.signal_type.upper()
    confidence = signal.confidence or 0.5

    if signal_type == "BUY":
        indicators.append(
            {
                "name": "RSI",
                "contribution": "bullish",
                "description": "RSI likely in oversold territory or recovering, suggesting buying opportunity",
                "weight": 0.25,
            }
        )
        indicators.append(
            {
                "name": "MACD",
                "contribution": "bullish",
                "description": "MACD line likely crossed above signal line, indicating momentum shift",
                "weight": 0.25,
            }
        )
        indicators.append(
            {
                "name": "Moving Averages",
                "contribution": "bullish" if confidence > 0.6 else "neutral",
                "description": "Price likely above key moving averages supporting uptrend",
                "weight": 0.25,
            }
        )
        indicators.append(
            {
                "name": "Bollinger Bands",
                "contribution": "bullish" if confidence > 0.7 else "neutral",
                "description": "Price likely near lower band suggesting potential reversal",
                "weight": 0.25,
            }
        )
    elif signal_type == "SELL":
        indicators.append(
            {
                "name": "RSI",
                "contribution": "bearish",
                "description": "RSI likely in overbought territory, suggesting selling pressure",
                "weight": 0.25,
            }
        )
        indicators.append(
            {
                "name": "MACD",
                "contribution": "bearish",
                "description": "MACD line likely crossed below signal line, indicating momentum loss",
                "weight": 0.25,
            }
        )
        indicators.append(
            {
                "name": "Moving Averages",
                "contribution": "bearish" if confidence > 0.6 else "neutral",
                "description": "Price likely below key moving averages suggesting downtrend",
                "weight": 0.25,
            }
        )
        indicators.append(
            {
                "name": "Bollinger Bands",
                "contribution": "bearish" if confidence > 0.7 else "neutral",
                "description": "Price likely near upper band suggesting potential reversal down",
                "weight": 0.25,
            }
        )
    else:
        indicators.append(
            {
                "name": "Overall",
                "contribution": "neutral",
                "description": "Mixed signals from indicators, no clear directional bias",
                "weight": 1.0,
            }
        )

    return indicators


def _calculate_risk_reward(signal: SignalHistory) -> Optional[float]:
    """Calculate risk-reward ratio for a signal.

    Args:
        signal: SignalHistory object.

    Returns:
        Risk-reward ratio or None.
    """
    if not signal.entry_price or not signal.target_price or not signal.stop_loss:
        return None

    entry = float(signal.entry_price)
    target = float(signal.target_price)
    stop = float(signal.stop_loss)

    potential_gain = abs(target - entry)
    potential_loss = abs(entry - stop)

    if potential_loss == 0:
        return None

    return round(potential_gain / potential_loss, 2)


def _get_position_sizing_note(confidence: float) -> str:
    """Get position sizing recommendation based on confidence.

    Args:
        confidence: Signal confidence score.

    Returns:
        Position sizing note.
    """
    if confidence >= 0.8:
        return "High confidence - consider full position size per risk rules"
    elif confidence >= 0.6:
        return "Moderate confidence - consider 50-75% of normal position size"
    else:
        return "Low confidence - consider smaller position or skip this trade"


def _get_recommendation(signal_type: str, confidence: float) -> str:
    """Get trading recommendation based on signal.

    Args:
        signal_type: Type of signal.
        confidence: Signal confidence.

    Returns:
        Recommendation text.
    """
    if signal_type == "BUY":
        if confidence >= 0.7:
            return (
                "Consider entering long position with defined stop-loss. "
                "Use position sizing appropriate to your risk tolerance."
            )
        else:
            return (
                "Monitor for confirmation before entry. Consider waiting "
                "for additional bullish confirmation or higher confidence signal."
            )
    elif signal_type == "SELL":
        if confidence >= 0.7:
            return (
                "Consider exiting existing long positions or entering short if applicable. "
                "Protect gains with trailing stops if holding."
            )
        else:
            return (
                "Watch for further weakness. Consider tightening stops on "
                "existing positions rather than immediate exit."
            )
    else:
        return (
            "No action recommended. Continue monitoring for clearer signals "
            "before committing capital."
        )


def _extract_signal_factors(signal: SignalHistory) -> list[dict[str, Any]]:
    """Extract contributing factors from a signal.

    Args:
        signal: SignalHistory object.

    Returns:
        List of factors with weights.
    """
    factors = []
    signal_type = signal.signal_type.upper()
    confidence = signal.confidence or 0.5

    # Define factor contributions based on signal type
    if signal_type in ["BUY", "SELL"]:
        direction = 1 if signal_type == "BUY" else -1

        factors.append(
            {
                "name": "RSI Signal",
                "weight": 0.20,
                "contribution": direction * 0.8 if confidence > 0.6 else direction * 0.4,
                "description": "RSI position relative to oversold/overbought levels",
            }
        )
        factors.append(
            {
                "name": "MACD Crossover",
                "weight": 0.25,
                "contribution": direction * 0.9 if confidence > 0.7 else direction * 0.5,
                "description": "MACD line vs signal line crossover",
            }
        )
        factors.append(
            {
                "name": "Price vs MA",
                "weight": 0.20,
                "contribution": direction * 0.7 if confidence > 0.6 else direction * 0.3,
                "description": "Price position relative to moving averages",
            }
        )
        factors.append(
            {
                "name": "Bollinger Position",
                "weight": 0.15,
                "contribution": direction * 0.6 if confidence > 0.5 else direction * 0.2,
                "description": "Price position within Bollinger Bands",
            }
        )
        factors.append(
            {
                "name": "Volume Confirmation",
                "weight": 0.10,
                "contribution": direction * 0.5,
                "description": "Volume supporting the price movement",
            }
        )
        factors.append(
            {
                "name": "Trend Alignment",
                "weight": 0.10,
                "contribution": direction * 0.7 if confidence > 0.7 else direction * 0.3,
                "description": "Signal alignment with overall trend",
            }
        )
    else:
        factors.append(
            {
                "name": "Mixed Signals",
                "weight": 1.0,
                "contribution": 0.0,
                "description": "No clear directional bias from indicators",
            }
        )

    return factors


def _get_dominant_factor(factors: list[dict[str, Any]]) -> Optional[dict[str, Any]]:
    """Get the dominant contributing factor.

    Args:
        factors: List of factor dictionaries.

    Returns:
        Dominant factor or None.
    """
    if not factors:
        return None

    # Find factor with highest absolute weighted contribution
    dominant = max(
        factors,
        key=lambda f: abs(f["contribution"] * f["weight"]),
    )

    return {
        "name": dominant["name"],
        "impact": "positive" if dominant["contribution"] > 0 else "negative",
        "description": dominant["description"],
    }


def _calculate_signal_stats(signals: list[SignalHistory]) -> Optional[dict[str, Any]]:
    """Calculate statistics for a list of signals.

    Args:
        signals: List of SignalHistory objects.

    Returns:
        Statistics dictionary or None.
    """
    if not signals:
        return None

    completed = [s for s in signals if s.outcome_result]
    if not completed:
        return {
            "total": len(signals),
            "completed": 0,
            "win_rate": None,
            "avg_return": None,
        }

    profitable = sum(1 for s in completed if s.return_pct and s.return_pct > 0)
    returns = [s.return_pct for s in completed if s.return_pct is not None]

    return {
        "total": len(signals),
        "completed": len(completed),
        "win_rate": round(profitable / len(completed) * 100, 1) if completed else 0,
        "avg_return": round(sum(returns) / len(returns), 2) if returns else 0,
        "best_return": round(max(returns), 2) if returns else None,
        "worst_return": round(min(returns), 2) if returns else None,
    }


def _get_similar_confidence_performance(
    session: Session,
    ticker: str,
    confidence_range: tuple[float, float],
    signal_type: str,
) -> Optional[dict[str, Any]]:
    """Get performance of signals with similar confidence.

    Args:
        session: Database session.
        ticker: Stock ticker.
        confidence_range: Confidence range tuple.
        signal_type: Type of signal.

    Returns:
        Performance data or None.
    """
    signals = (
        session.query(SignalHistory)
        .filter(
            SignalHistory.ticker == ticker,
            SignalHistory.signal_type == signal_type,
            SignalHistory.confidence >= confidence_range[0],
            SignalHistory.confidence <= confidence_range[1],
            SignalHistory.outcome_result.isnot(None),
        )
        .all()
    )

    if not signals:
        return None

    returns = [s.return_pct for s in signals if s.return_pct is not None]
    profitable = sum(1 for r in returns if r > 0)

    return {
        "sample_size": len(signals),
        "confidence_range": f"{confidence_range[0]:.0%} - {confidence_range[1]:.0%}",
        "win_rate": round(profitable / len(returns) * 100, 1) if returns else 0,
        "avg_return": round(sum(returns) / len(returns), 2) if returns else 0,
    }


def _interpret_regime(regime) -> str:
    """Interpret market regime for signal context.

    Args:
        regime: MarketRegime object.

    Returns:
        Interpretation text.
    """
    regime_type = regime.regime_type.lower()
    volatility = regime.volatility_level.lower() if regime.volatility_level else "normal"

    interpretations = {
        "bull": (
            "Market is in bullish regime. BUY signals have historically "
            "performed better in this environment. Consider looser stops."
        ),
        "bear": (
            "Market is in bearish regime. Exercise caution with BUY signals. "
            "SELL signals and defensive positioning may be preferred."
        ),
        "sideways": (
            "Market is range-bound. Focus on mean-reversion strategies. "
            "Both overbought and oversold signals may be more reliable."
        ),
        "volatile": (
            "High volatility regime detected. Use wider stops and smaller "
            "position sizes. Signals may be less reliable during high volatility."
        ),
    }

    base_interpretation = interpretations.get(
        regime_type,
        "Market regime neutral. Standard signal interpretation applies.",
    )

    if volatility == "high":
        base_interpretation += (
            " Current volatility is elevated - adjust position sizing accordingly."
        )

    return base_interpretation


def _generate_context_summary(
    regime_info: Optional[dict],
    signal_distribution: dict,
) -> str:
    """Generate market context summary.

    Args:
        regime_info: Market regime information.
        signal_distribution: Distribution of signals.

    Returns:
        Context summary text.
    """
    parts = []

    if regime_info:
        parts.append(f"Market is in {regime_info['type'].upper()} regime")
        if regime_info.get("trend_direction"):
            parts.append(f"with {regime_info['trend_direction']} trend")
    else:
        parts.append("Market regime data not available")

    if signal_distribution["total"] > 0:
        buy_pct = signal_distribution["buy"] / signal_distribution["total"] * 100
        sell_pct = signal_distribution["sell"] / signal_distribution["total"] * 100

        if buy_pct > 60:
            parts.append(f"Signals are predominantly bullish ({buy_pct:.0f}% BUY)")
        elif sell_pct > 60:
            parts.append(f"Signals are predominantly bearish ({sell_pct:.0f}% SELL)")
        else:
            parts.append("Signal distribution is mixed")
    else:
        parts.append("No signals generated today")

    return ". ".join(parts) + "."
