"""Batch query utilities for optimized database access.

Phase 5 - EPIC 5.5: Database Performance Tuning.
Provides efficient batch operations and query optimization.
"""

import logging
from datetime import date
from typing import Any, TypeVar

from sqlalchemy import and_, func
from sqlalchemy.orm import Session

from src.database.connection import get_db_context
from src.database.models import (
    Indicator,
    MarketRegime,
    SignalHistory,
    StockProfile,
    WsDseDailyPrice,
)

logger = logging.getLogger(__name__)

T = TypeVar("T")

# =============================================================================
# Batch Query Configuration
# =============================================================================

DEFAULT_BATCH_SIZE = 1000
MAX_BATCH_SIZE = 5000


# =============================================================================
# OHLCV Data Batch Queries
# =============================================================================


def fetch_prices_batch(
    tickers: list[str],
    start_date: date,
    end_date: date,
    session: Session | None = None,
) -> dict[str, list[dict[str, Any]]]:
    """Fetch OHLCV data for multiple tickers in a single query.

    Args:
        tickers: List of stock ticker symbols.
        start_date: Start date for data.
        end_date: End date for data.
        session: Optional database session.

    Returns:
        Dictionary mapping ticker to list of price records.
    """

    def _execute(sess: Session) -> dict[str, list[dict[str, Any]]]:
        results: dict[str, list[dict[str, Any]]] = {t: [] for t in tickers}

        query = (
            sess.query(WsDseDailyPrice)
            .filter(
                WsDseDailyPrice.txn_scrip.in_(tickers),
                WsDseDailyPrice.txn_date >= start_date,
                WsDseDailyPrice.txn_date <= end_date,
            )
            .order_by(WsDseDailyPrice.txn_scrip, WsDseDailyPrice.txn_date)
        )

        for record in query.yield_per(DEFAULT_BATCH_SIZE):
            results[record.txn_scrip].append(
                {
                    "date": record.txn_date,
                    "open": float(record.txn_open),
                    "high": float(record.txn_high),
                    "low": float(record.txn_low),
                    "close": float(record.txn_close),
                    "volume": record.txn_volume,
                }
            )

        return results

    if session:
        return _execute(session)

    with get_db_context() as sess:
        return _execute(sess)


def fetch_latest_prices(
    tickers: list[str],
    session: Session | None = None,
) -> dict[str, dict[str, Any]]:
    """Fetch latest price for multiple tickers.

    Uses subquery to find max date per ticker for efficiency.

    Args:
        tickers: List of stock ticker symbols.
        session: Optional database session.

    Returns:
        Dictionary mapping ticker to latest price record.
    """

    def _execute(sess: Session) -> dict[str, dict[str, Any]]:
        # Subquery to get max date per ticker
        subq = (
            sess.query(
                WsDseDailyPrice.txn_scrip,
                func.max(WsDseDailyPrice.txn_date).label("max_date"),
            )
            .filter(WsDseDailyPrice.txn_scrip.in_(tickers))
            .group_by(WsDseDailyPrice.txn_scrip)
            .subquery()
        )

        # Main query joining with subquery
        query = sess.query(WsDseDailyPrice).join(
            subq,
            and_(
                WsDseDailyPrice.txn_scrip == subq.c.txn_scrip,
                WsDseDailyPrice.txn_date == subq.c.max_date,
            ),
        )

        results = {}
        for record in query:
            results[record.txn_scrip] = {
                "date": record.txn_date,
                "open": float(record.txn_open),
                "high": float(record.txn_high),
                "low": float(record.txn_low),
                "close": float(record.txn_close),
                "volume": record.txn_volume,
            }

        return results

    if session:
        return _execute(session)

    with get_db_context() as sess:
        return _execute(sess)


# =============================================================================
# Indicator Batch Queries
# =============================================================================


def fetch_indicators_batch(
    tickers: list[str],
    start_date: date,
    end_date: date,
    session: Session | None = None,
) -> dict[str, list[dict[str, Any]]]:
    """Fetch indicators for multiple tickers in a single query.

    Args:
        tickers: List of stock ticker symbols.
        start_date: Start date for data.
        end_date: End date for data.
        session: Optional database session.

    Returns:
        Dictionary mapping ticker to list of indicator records.
    """

    def _execute(sess: Session) -> dict[str, list[dict[str, Any]]]:
        results: dict[str, list[dict[str, Any]]] = {t: [] for t in tickers}

        query = (
            sess.query(Indicator)
            .filter(
                Indicator.scrip.in_(tickers),
                Indicator.trading_date >= start_date,
                Indicator.trading_date <= end_date,
                Indicator.status == "CALCULATED",
            )
            .order_by(Indicator.scrip, Indicator.trading_date)
        )

        for record in query.yield_per(DEFAULT_BATCH_SIZE):
            results[record.scrip].append(
                {
                    "date": record.trading_date,
                    "indicators": record.indicators,
                    "computed_at": record.computed_at,
                }
            )

        return results

    if session:
        return _execute(session)

    with get_db_context() as sess:
        return _execute(sess)


def fetch_latest_indicators(
    tickers: list[str],
    session: Session | None = None,
) -> dict[str, dict[str, Any]]:
    """Fetch latest indicators for multiple tickers.

    Args:
        tickers: List of stock ticker symbols.
        session: Optional database session.

    Returns:
        Dictionary mapping ticker to latest indicator record.
    """

    def _execute(sess: Session) -> dict[str, dict[str, Any]]:
        # Subquery to get max date per ticker
        subq = (
            sess.query(
                Indicator.scrip,
                func.max(Indicator.trading_date).label("max_date"),
            )
            .filter(
                Indicator.scrip.in_(tickers),
                Indicator.status == "CALCULATED",
            )
            .group_by(Indicator.scrip)
            .subquery()
        )

        # Main query
        query = sess.query(Indicator).join(
            subq,
            and_(
                Indicator.scrip == subq.c.scrip,
                Indicator.trading_date == subq.c.max_date,
            ),
        )

        results = {}
        for record in query:
            results[record.scrip] = {
                "date": record.trading_date,
                "indicators": record.indicators,
                "computed_at": record.computed_at,
            }

        return results

    if session:
        return _execute(session)

    with get_db_context() as sess:
        return _execute(sess)


# =============================================================================
# Signal History Batch Queries
# =============================================================================


def fetch_signals_batch(
    tickers: list[str] | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    signal_types: list[str] | None = None,
    min_confidence: float | None = None,
    with_outcomes_only: bool = False,
    session: Session | None = None,
    limit: int = MAX_BATCH_SIZE,
) -> list[dict[str, Any]]:
    """Fetch signals with flexible filtering.

    Args:
        tickers: Optional list of tickers to filter.
        start_date: Optional start date filter.
        end_date: Optional end date filter.
        signal_types: Optional list of signal types.
        min_confidence: Optional minimum confidence threshold.
        with_outcomes_only: Only return signals with outcomes.
        session: Optional database session.
        limit: Maximum number of results.

    Returns:
        List of signal dictionaries.
    """

    def _execute(sess: Session) -> list[dict[str, Any]]:
        query = sess.query(SignalHistory)

        # Apply filters
        if tickers:
            query = query.filter(SignalHistory.ticker.in_(tickers))

        if start_date:
            query = query.filter(SignalHistory.signal_date >= start_date)

        if end_date:
            query = query.filter(SignalHistory.signal_date <= end_date)

        if signal_types:
            query = query.filter(SignalHistory.signal_type.in_(signal_types))

        if min_confidence is not None:
            query = query.filter(SignalHistory.confidence >= min_confidence)

        if with_outcomes_only:
            query = query.filter(SignalHistory.outcome_result.isnot(None))

        query = query.order_by(SignalHistory.signal_date.desc()).limit(limit)

        results = []
        for signal in query:
            results.append(
                {
                    "id": signal.id,
                    "ticker": signal.ticker,
                    "signal_date": signal.signal_date,
                    "signal_type": signal.signal_type,
                    "confidence": float(signal.confidence) if signal.confidence else None,
                    "entry_price": float(signal.entry_price),
                    "target_price": float(signal.target_price) if signal.target_price else None,
                    "stop_loss": float(signal.stop_loss) if signal.stop_loss else None,
                    "outcome_result": signal.outcome_result,
                    "return_pct": float(signal.return_pct) if signal.return_pct else None,
                }
            )

        return results

    if session:
        return _execute(session)

    with get_db_context() as sess:
        return _execute(sess)


def batch_insert_signals(
    signals: list[dict[str, Any]],
    session: Session | None = None,
    batch_size: int = DEFAULT_BATCH_SIZE,
) -> int:
    """Insert multiple signals efficiently using batch operations.

    Args:
        signals: List of signal dictionaries.
        session: Optional database session.
        batch_size: Number of records per batch.

    Returns:
        Number of signals inserted.
    """

    def _execute(sess: Session) -> int:
        inserted = 0

        for i in range(0, len(signals), batch_size):
            batch = signals[i : i + batch_size]
            objects = []

            for sig in batch:
                obj = SignalHistory(
                    ticker=sig["ticker"],
                    signal_date=sig["signal_date"],
                    signal_type=sig["signal_type"],
                    confidence=sig.get("confidence"),
                    entry_price=sig["entry_price"],
                    target_price=sig.get("target_price"),
                    stop_loss=sig.get("stop_loss"),
                    decision_tree=sig.get("decision_tree"),
                    indicators_snapshot=sig.get("indicators_snapshot"),
                    market_regime=sig.get("market_regime"),
                )
                objects.append(obj)

            sess.bulk_save_objects(objects)
            sess.flush()
            inserted += len(objects)

            logger.debug(f"Inserted batch of {len(objects)} signals")

        return inserted

    if session:
        return _execute(session)

    with get_db_context() as sess:
        return _execute(sess)


def batch_update_signal_outcomes(
    updates: list[dict[str, Any]],
    session: Session | None = None,
) -> int:
    """Update signal outcomes in batch using efficient UPDATE.

    Args:
        updates: List of dicts with signal_id and outcome fields.
        session: Optional database session.

    Returns:
        Number of signals updated.
    """

    def _execute(sess: Session) -> int:
        updated = 0

        for update in updates:
            signal_id = update.get("signal_id") or update.get("id")
            if not signal_id:
                continue

            result = (
                sess.query(SignalHistory)
                .filter(SignalHistory.id == signal_id)
                .update(
                    {
                        SignalHistory.outcome_date: update.get("outcome_date"),
                        SignalHistory.outcome_price: update.get("outcome_price"),
                        SignalHistory.outcome_result: update.get("outcome_result"),
                        SignalHistory.return_pct: update.get("return_pct"),
                    }
                )
            )
            updated += result

        return updated

    if session:
        return _execute(session)

    with get_db_context() as sess:
        return _execute(sess)


# =============================================================================
# Stock Profile Batch Queries
# =============================================================================


def fetch_profiles_batch(
    tickers: list[str],
    session: Session | None = None,
) -> dict[str, dict[str, Any]]:
    """Fetch stock profiles for multiple tickers.

    Args:
        tickers: List of ticker symbols.
        session: Optional database session.

    Returns:
        Dictionary mapping ticker to profile data.
    """

    def _execute(sess: Session) -> dict[str, dict[str, Any]]:
        query = sess.query(StockProfile).filter(StockProfile.ticker.in_(tickers))

        results = {}
        for profile in query:
            results[profile.ticker] = {
                "rsi_overbought": float(profile.rsi_overbought),
                "rsi_oversold": float(profile.rsi_oversold),
                "volatility_category": profile.volatility_category,
                "avg_true_range": float(profile.avg_true_range) if profile.avg_true_range else None,
                "typical_volume": profile.typical_volume,
                "support_levels": profile.support_levels,
                "resistance_levels": profile.resistance_levels,
            }

        return results

    if session:
        return _execute(session)

    with get_db_context() as sess:
        return _execute(sess)


# =============================================================================
# Market Regime Batch Queries
# =============================================================================


def fetch_regimes_range(
    start_date: date,
    end_date: date,
    session: Session | None = None,
) -> list[dict[str, Any]]:
    """Fetch market regimes for a date range.

    Args:
        start_date: Start date.
        end_date: End date.
        session: Optional database session.

    Returns:
        List of regime dictionaries.
    """

    def _execute(sess: Session) -> list[dict[str, Any]]:
        query = (
            sess.query(MarketRegime)
            .filter(
                MarketRegime.regime_date >= start_date,
                MarketRegime.regime_date <= end_date,
            )
            .order_by(MarketRegime.regime_date)
        )

        results = []
        for regime in query:
            results.append(
                {
                    "date": regime.regime_date,
                    "type": regime.regime_type,
                    "confidence": float(regime.confidence) if regime.confidence else None,
                    "market_breadth": (
                        float(regime.market_breadth) if regime.market_breadth else None
                    ),
                    "volatility_index": (
                        float(regime.volatility_index) if regime.volatility_index else None
                    ),
                }
            )

        return results

    if session:
        return _execute(session)

    with get_db_context() as sess:
        return _execute(sess)


# =============================================================================
# Aggregation Queries
# =============================================================================


def get_signal_statistics(
    ticker: str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    session: Session | None = None,
) -> dict[str, Any]:
    """Get aggregated signal statistics.

    Args:
        ticker: Optional ticker filter.
        start_date: Optional start date.
        end_date: Optional end date.
        session: Optional database session.

    Returns:
        Statistics dictionary.
    """

    def _execute(sess: Session) -> dict[str, Any]:
        query = sess.query(
            func.count(SignalHistory.id).label("total"),
            func.count(SignalHistory.outcome_result).label("completed"),
            func.avg(SignalHistory.confidence).label("avg_confidence"),
            func.avg(SignalHistory.return_pct).label("avg_return"),
            func.sum(func.cast(SignalHistory.return_pct > 0, type_=sa.Integer)).label("profitable"),
        )

        if ticker:
            query = query.filter(SignalHistory.ticker == ticker)

        if start_date:
            query = query.filter(SignalHistory.signal_date >= start_date)

        if end_date:
            query = query.filter(SignalHistory.signal_date <= end_date)

        result = query.first()

        total = result.total or 0
        completed = result.completed or 0
        profitable = result.profitable or 0

        return {
            "total_signals": total,
            "completed_signals": completed,
            "pending_signals": total - completed,
            "avg_confidence": float(result.avg_confidence) if result.avg_confidence else None,
            "avg_return": float(result.avg_return) if result.avg_return else None,
            "win_rate": (profitable / completed * 100) if completed > 0 else None,
        }

    if session:
        return _execute(session)

    with get_db_context() as sess:
        return _execute(sess)


# Need sqlalchemy import for cast
import sqlalchemy as sa


def get_ticker_performance_summary(
    session: Session | None = None,
    limit: int = 50,
) -> list[dict[str, Any]]:
    """Get performance summary per ticker.

    Args:
        session: Optional database session.
        limit: Maximum number of tickers.

    Returns:
        List of ticker performance summaries.
    """

    def _execute(sess: Session) -> list[dict[str, Any]]:
        query = (
            sess.query(
                SignalHistory.ticker,
                func.count(SignalHistory.id).label("total"),
                func.avg(SignalHistory.return_pct).label("avg_return"),
                func.sum(
                    func.cast(
                        and_(
                            SignalHistory.return_pct.isnot(None),
                            SignalHistory.return_pct > 0,
                        ),
                        type_=sa.Integer,
                    )
                ).label("profitable"),
                func.count(SignalHistory.outcome_result).label("completed"),
            )
            .filter(SignalHistory.outcome_result.isnot(None))
            .group_by(SignalHistory.ticker)
            .order_by(func.count(SignalHistory.id).desc())
            .limit(limit)
        )

        results = []
        for row in query:
            win_rate = (row.profitable / row.completed * 100) if row.completed > 0 else 0

            results.append(
                {
                    "ticker": row.ticker,
                    "total_signals": row.total,
                    "completed_signals": row.completed,
                    "avg_return": float(row.avg_return) if row.avg_return else 0,
                    "win_rate": round(win_rate, 1),
                }
            )

        return results

    if session:
        return _execute(session)

    with get_db_context() as sess:
        return _execute(sess)
