"""API routes for backtesting, signals, and exit management.

Endpoints:
- GET /api/v1/exit-signals: List exit signals for date
- GET /api/v1/signals: List all signals
- GET /api/v1/signals/{ticker}: Signals for specific ticker
- GET /api/v1/analyze/{ticker}: Generate real-time signal analysis
- GET /api/v1/backtest: Backtest performance metrics
- POST /api/v1/backtest/report: Generate backtest report
"""

import logging
from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from src.backtesting.analyzer import BacktestAnalyzer
from src.database.connection import get_company_info_db_context, get_db_context
from src.database.models import Company, SignalHistory
from src.fast_track.signal_engine import AdaptiveSignalEngine

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["backtesting"])


def get_session() -> Session:
    """Get database session."""
    with get_db_context() as session:
        yield session


@router.get("/exit-signals")
async def get_exit_signals(
    signal_date: date | None = Query(None, description="Signal date (default: today)"),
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

        # Build exit data from signals
        exit_data = []
        for signal in exit_signals:
            exit_data.append(
                {
                    "ticker": signal.ticker,
                    "signal_type": signal.signal_type,
                    "entry_price": float(signal.entry_price),
                    "exit_price": float(signal.outcome_price) if signal.outcome_price else None,
                    "exit_reason": signal.outcome_result,
                    "return_pct": signal.return_pct,
                    "hold_days": (
                        (signal.outcome_date - signal.signal_date).days
                        if signal.outcome_date
                        else None
                    ),
                }
            )

        return {
            "date": str(signal_date),
            "total_exits": len(exit_data),
            "exits": exit_data,
        }

    except Exception as e:
        logger.error(f"Error fetching exit signals: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.get("/signals")
async def get_signals(
    start_date: date | None = Query(None),
    end_date: date | None = Query(None),
    signal_type: str | None = Query(None),
    sector: str | None = Query(None, description="Filter by sector"),
    category: str | None = Query(None, description="Filter by market category (A, B, Z, N)"),
    limit: int = Query(100, le=1000),
    session: Session = Depends(get_session),
) -> dict:
    """Get all signals with optional filtering.

    Args:
        start_date: Filter signals from start date
        end_date: Filter signals until end date
        signal_type: Filter by signal type (BUY, SELL, HOLD)
        sector: Filter by sector name
        category: Filter by market category (A, B, Z, N)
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

        # Get company info (sector, category) from separate database
        tickers = [s.ticker for s in signals]
        company_info = {}
        if tickers:
            with get_company_info_db_context() as company_session:
                companies = (
                    company_session.query(Company).filter(Company.trading_code.in_(tickers)).all()
                )
                company_info = {
                    c.trading_code: {"sector": c.sector, "category": c.market_category}
                    for c in companies
                }

        signal_data = []
        for signal in signals:
            info = company_info.get(signal.ticker, {})
            signal_sector = info.get("sector")
            signal_category = info.get("category")

            # Apply sector/category filters (post-query since different database)
            if sector and signal_sector != sector:
                continue
            if category and signal_category != category:
                continue

            # Extract total_score from decision_tree JSON if available
            total_score = None
            if signal.decision_tree and isinstance(signal.decision_tree, dict):
                total_score = signal.decision_tree.get("total_score")

            signal_data.append(
                {
                    "ticker": signal.ticker,
                    "signal_date": str(signal.signal_date),
                    "signal_type": signal.signal_type,
                    "confidence": signal.confidence,
                    "total_score": float(total_score) if total_score is not None else None,
                    "entry_price": float(signal.entry_price),
                    "target_price": float(signal.target_price) if signal.target_price else None,
                    "stop_loss": float(signal.stop_loss) if signal.stop_loss else None,
                    "outcome_result": signal.outcome_result,
                    "return_pct": signal.return_pct,
                    "sector": signal_sector,
                    "category": signal_category,
                }
            )

        return {
            "total": len(signal_data),
            "signals": signal_data,
        }

    except Exception as e:
        logger.error(f"Error fetching signals: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e)) from e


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
        signals = (
            session.query(SignalHistory)
            .filter(SignalHistory.ticker == ticker)
            .order_by(SignalHistory.signal_date.desc())
            .limit(limit)
            .all()
        )

        if not signals:
            raise HTTPException(status_code=404, detail=f"No signals found for ticker {ticker}")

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
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.get("/analyze/{ticker}")
async def analyze_ticker(
    ticker: str,
    target_date: date | None = Query(None, description="Analysis date (default: today)"),
    session: Session = Depends(get_session),
) -> dict:
    """Generate real-time signal analysis for a ticker.

    Returns comprehensive signal with:
    - Signal type (BUY/SELL/HOLD)
    - Confidence score
    - Entry, target, and stop loss prices
    - Risk/reward ratio
    - Score breakdown (7 components)
    - Decision tree reasoning

    Args:
        ticker: Stock symbol (e.g., GP, BATBC)
        target_date: Date to analyze (default: today)
        session: Database session

    Returns:
        Dict with complete signal analysis
    """
    try:
        ticker = ticker.upper()

        # Get company info for sector
        sector = None
        with get_company_info_db_context() as company_session:
            company = company_session.query(Company).filter(Company.trading_code == ticker).first()
            if company:
                sector = company.sector

        # Generate signal
        engine = AdaptiveSignalEngine(session=session)
        signal = engine.generate_signal(ticker, target_date)

        if not signal:
            raise HTTPException(
                status_code=404,
                detail=f"Could not generate signal for {ticker}. Check if ticker exists and has sufficient data.",
            )

        # Build response
        return {
            "success": True,
            "ticker": ticker,
            "sector": sector,
            "signal_date": str(signal.signal_date),
            "signal": {
                "type": signal.signal_type,
                "confidence": round(signal.confidence, 2),
                "total_score": round(signal.total_score, 3),
            },
            "prices": {
                "entry": round(signal.entry_price, 2),
                "target": round(signal.target_price, 2),
                "stop_loss": round(signal.stop_loss, 2),
                "risk_reward": round(signal.risk_reward, 2),
            },
            "hold_period": {
                "min_days": signal.recommended_hold_period[0],
                "max_days": signal.recommended_hold_period[1],
            },
            "trailing_stop": round(signal.trailing_stop, 2),
            "scores": {k: round(v, 3) for k, v in signal.scores.items()},
            "weights": signal.weights,
            "decision_tree": signal.decision_tree,
            "warnings": signal.warnings,
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error analyzing {ticker}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.get("/backtest")
async def get_backtest_metrics(
    start_date: date | None = Query(None),
    end_date: date | None = Query(None),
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
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.post("/backtest/report")
async def generate_backtest_report(
    start_date: date | None = Query(None),
    end_date: date | None = Query(None),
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
        raise HTTPException(status_code=500, detail=str(e)) from e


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
        signals = (
            session.query(SignalHistory)
            .filter(
                SignalHistory.ticker == ticker,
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
            sum(s.return_pct for s in signals if s.return_pct) / len(signals) if signals else 0.0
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
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.get("/filters/sectors")
async def get_sectors() -> dict:
    """Get list of all available sectors.

    Returns:
        Dict with list of sector names
    """
    try:
        with get_company_info_db_context() as session:
            sectors = (
                session.query(Company.sector)
                .filter(Company.sector.isnot(None))
                .distinct()
                .order_by(Company.sector)
                .all()
            )
            return {"sectors": [s[0] for s in sectors if s[0]]}
    except Exception as e:
        logger.error(f"Error fetching sectors: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.get("/filters/categories")
async def get_categories() -> dict:
    """Get list of all available market categories.

    Returns:
        Dict with list of category codes (A, B, Z, N)
    """
    try:
        with get_company_info_db_context() as session:
            categories = (
                session.query(Company.market_category)
                .filter(Company.market_category.isnot(None))
                .distinct()
                .order_by(Company.market_category)
                .all()
            )
            return {"categories": [c[0] for c in categories if c[0]]}
    except Exception as e:
        logger.error(f"Error fetching categories: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e)) from e
