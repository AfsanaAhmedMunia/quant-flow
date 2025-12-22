"""API routes for backtesting, signals, and exit management.

Endpoints:
- GET /api/v1/exit-signals: List exit signals for date
- GET /api/v1/signals: List all signals
- GET /api/v1/signals/{ticker}: Signals for specific ticker
- GET /api/v1/backtest: Backtest performance metrics
- POST /api/v1/backtest/report: Generate backtest report
"""

import logging
from datetime import date, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from src.database.connection import get_db_context
from src.database.models import SignalHistory, Scrip
from src.backtesting.analyzer import BacktestAnalyzer
from src.backtesting.outcome_tracker import SignalOutcomeTracker

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["backtesting"])


def get_session() -> Session:
    """Get database session."""
    with get_db_context() as session:
        yield session


@router.get("/exit-signals")
async def get_exit_signals(
    signal_date: Optional[date] = Query(None, description="Signal date (default: today)"),
    session: Session = Depends(get_session),
) -> dict:
    """Get exit signals for a specific date.

    Returns list of tickers with exit reasons.

    Args:
        signal_date: Date to query (default: today)
        session: Database session

    Returns:
        Dict with exit signals data
    """
    try:
        if signal_date is None:
            signal_date = date.today()

        # Query for signals with outcome_result = 'manual_exit' or time-based exits
        exit_signals = (
            session.query(SignalHistory)
            .filter(
                SignalHistory.signal_date <= signal_date,
                SignalHistory.outcome_result.in_(["manual_exit", "stop_loss", "target_hit"]),
                SignalHistory.outcome_date == signal_date,
            )
            .all()
        )

        # Get scrip symbols for each exit
        exit_data = []
        for signal in exit_signals:
            scrip = session.query(Scrip).filter_by(id=signal.scrip_id).first()
            exit_data.append(
                {
                    "ticker": scrip.symbol if scrip else f"ID_{signal.scrip_id}",
                    "signal_type": signal.signal_type,
                    "entry_price": float(signal.entry_price),
                    "exit_price": float(signal.outcome_price) if signal.outcome_price else None,
                    "exit_reason": signal.outcome_result,
                    "return_pct": signal.return_pct,
                    "hold_days": (signal.outcome_date - signal.signal_date).days
                    if signal.outcome_date
                    else None,
                }
            )

        return {
            "date": str(signal_date),
            "total_exits": len(exit_data),
            "exits": exit_data,
        }

    except Exception as e:
        logger.error(f"Error fetching exit signals: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/signals")
async def get_signals(
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    signal_type: Optional[str] = Query(None),
    limit: int = Query(100, le=1000),
    session: Session = Depends(get_session),
) -> dict:
    """Get all signals with optional filtering.

    Args:
        start_date: Filter signals from start date
        end_date: Filter signals until end date
        signal_type: Filter by signal type (BUY, SELL, HOLD)
        limit: Maximum number of results
        session: Database session

    Returns:
        Dict with signals data
    """
    try:
        query = session.query(SignalHistory)

        if start_date:
            query = query.filter(SignalHistory.signal_date >= start_date)

        if end_date:
            query = query.filter(SignalHistory.signal_date <= end_date)

        if signal_type:
            query = query.filter(SignalHistory.signal_type == signal_type)

        signals = query.order_by(SignalHistory.signal_date.desc()).limit(limit).all()

        signal_data = []
        for signal in signals:
            scrip = session.query(Scrip).filter_by(id=signal.scrip_id).first()
            signal_data.append(
                {
                    "ticker": scrip.symbol if scrip else f"ID_{signal.scrip_id}",
                    "signal_date": str(signal.signal_date),
                    "signal_type": signal.signal_type,
                    "confidence": signal.confidence,
                    "entry_price": float(signal.entry_price),
                    "target_price": float(signal.target_price) if signal.target_price else None,
                    "stop_loss": float(signal.stop_loss) if signal.stop_loss else None,
                    "outcome_result": signal.outcome_result,
                    "return_pct": signal.return_pct,
                }
            )

        return {
            "total": len(signal_data),
            "signals": signal_data,
        }

    except Exception as e:
        logger.error(f"Error fetching signals: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/signals/{ticker}")
async def get_ticker_signals(
    ticker: str,
    limit: int = Query(50, le=500),
    session: Session = Depends(get_session),
) -> dict:
    """Get signals for specific ticker.

    Args:
        ticker: Stock symbol
        limit: Maximum number of results
        session: Database session

    Returns:
        Dict with ticker signals data
    """
    try:
        scrip = session.query(Scrip).filter_by(symbol=ticker).first()
        if not scrip:
            raise HTTPException(status_code=404, detail=f"Ticker {ticker} not found")

        signals = (
            session.query(SignalHistory)
            .filter(SignalHistory.scrip_id == scrip.id)
            .order_by(SignalHistory.signal_date.desc())
            .limit(limit)
            .all()
        )

        signal_data = [
            {
                "signal_date": str(signal.signal_date),
                "signal_type": signal.signal_type,
                "confidence": signal.confidence,
                "entry_price": float(signal.entry_price),
                "target_price": float(signal.target_price) if signal.target_price else None,
                "stop_loss": float(signal.stop_loss) if signal.stop_loss else None,
                "outcome_result": signal.outcome_result,
                "return_pct": signal.return_pct,
            }
            for signal in signals
        ]

        return {
            "ticker": ticker,
            "total": len(signal_data),
            "signals": signal_data,
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching signals for {ticker}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/backtest")
async def get_backtest_metrics(
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
) -> dict:
    """Get backtesting performance metrics.

    Args:
        start_date: Analysis start date (default: 30 days ago)
        end_date: Analysis end date (default: today)

    Returns:
        Dict with performance metrics
    """
    try:
        if end_date is None:
            end_date = date.today()

        if start_date is None:
            start_date = end_date - timedelta(days=30)

        analyzer = BacktestAnalyzer()
        metrics = analyzer.analyze_performance(start_date, end_date)

        return metrics

    except Exception as e:
        logger.error(f"Error getting backtest metrics: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/backtest/report")
async def generate_backtest_report(
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    format_type: str = Query("json", regex="^(json|markdown|csv)$"),
) -> dict:
    """Generate backtest report in specified format.

    Args:
        start_date: Report start date (default: 7 days ago)
        end_date: Report end date (default: today)
        format_type: Report format (json, markdown, csv)

    Returns:
        Dict with report data
    """
    try:
        if end_date is None:
            end_date = date.today()

        if start_date is None:
            start_date = end_date - timedelta(days=7)

        analyzer = BacktestAnalyzer()
        report = analyzer.generate_report(start_date, end_date, format_type=format_type)

        return {
            "format": format_type,
            "start_date": str(start_date),
            "end_date": str(end_date),
            "report": report,
        }

    except Exception as e:
        logger.error(f"Error generating backtest report: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/signals/performance/{ticker}")
async def get_ticker_performance(
    ticker: str,
    session: Session = Depends(get_session),
) -> dict:
    """Get performance summary for a ticker.

    Args:
        ticker: Stock symbol
        session: Database session

    Returns:
        Dict with performance stats
    """
    try:
        scrip = session.query(Scrip).filter_by(symbol=ticker).first()
        if not scrip:
            raise HTTPException(status_code=404, detail=f"Ticker {ticker} not found")

        signals = (
            session.query(SignalHistory)
            .filter(
                SignalHistory.scrip_id == scrip.id,
                SignalHistory.outcome_result.isnot(None),
            )
            .all()
        )

        if not signals:
            return {
                "ticker": ticker,
                "total_signals": 0,
                "win_rate": 0.0,
                "avg_return": 0.0,
            }

        profitable = sum(1 for s in signals if s.return_pct and s.return_pct > 0)
        win_rate = profitable / len(signals) * 100 if signals else 0.0
        avg_return = (
            sum(s.return_pct for s in signals if s.return_pct) / len(signals)
            if signals
            else 0.0
        )

        return {
            "ticker": ticker,
            "total_signals": len(signals),
            "profitable_signals": profitable,
            "losing_signals": len(signals) - profitable,
            "win_rate": round(win_rate, 2),
            "avg_return": round(avg_return, 2),
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting performance for {ticker}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
