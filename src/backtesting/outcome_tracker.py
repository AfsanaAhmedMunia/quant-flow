"""Signal outcome tracking and validation.

Tracks generated signals and validates them against actual price movements
to measure signal accuracy and performance.

Classes:
    SignalOutcomeTracker: Main tracker for signal outcomes
"""

import logging
from datetime import date, datetime, timedelta
from typing import Any

import pandas as pd
from sqlalchemy.orm import Session

from src.database.connection import get_db_session
from src.database.models import SignalHistory, WsDseDailyPrice

logger = logging.getLogger(__name__)


class SignalOutcomeTracker:
    """Track signals in signal_history table for validation.

    Handles:
    - Storing signal details (type, confidence, prices, targets)
    - Tracking indicator snapshots and decision tree
    - Evaluating outcomes against actual price movements
    - Batch updating outcomes for pending signals
    """

    def __init__(self, session: Session | None = None):
        """Initialize tracker with optional database session.

        Args:
            session: SQLAlchemy session. If None, creates new context per operation.
        """
        self.session = session
        self._managed_session = None

    def _get_session(self) -> Session:
        """Get or create database session.

        If a session was provided at init, use it.
        Otherwise, create a new session for each operation.
        """
        if self.session:
            return self.session
        # Create a new session each time if no session provided
        if self._managed_session is None:
            self._managed_session = get_db_session()
        return self._managed_session

    def track_signal(
        self,
        ticker: str,
        signal_date: date,
        signal_type: str,
        confidence: float,
        entry_price: float,
        target_price: float | None = None,
        stop_loss: float | None = None,
        decision_tree: dict | None = None,
        indicators_snapshot: dict | None = None,
        market_regime: str | None = None,
    ) -> bool:
        """Store signal details for future validation.

        Uses upsert logic: updates existing record if (ticker, signal_date) exists,
        otherwise inserts new record.

        Args:
            ticker: Stock symbol
            signal_date: Date signal was generated
            signal_type: BUY, SELL, HOLD, STRONG_BUY, STRONG_SELL
            confidence: Confidence score (0.0-1.0)
            entry_price: Recommended entry price
            target_price: Profit target
            stop_loss: Stop loss level
            decision_tree: Complete reasoning chain
            indicators_snapshot: Indicator values at signal time
            market_regime: Market regime (bull, bear, sideways, volatile)

        Returns:
            True if signal tracked successfully, False otherwise
        """
        try:
            session = self._get_session()

            # Check for existing signal (upsert logic)
            existing_signal = (
                session.query(SignalHistory)
                .filter(
                    SignalHistory.ticker == ticker,
                    SignalHistory.signal_date == signal_date,
                )
                .first()
            )

            if existing_signal:
                # Update existing record
                existing_signal.signal_type = signal_type
                existing_signal.confidence = confidence
                existing_signal.entry_price = entry_price
                existing_signal.target_price = target_price
                existing_signal.stop_loss = stop_loss
                existing_signal.decision_tree = decision_tree or {}
                existing_signal.indicators_snapshot = indicators_snapshot or {}
                existing_signal.market_regime = market_regime
                existing_signal.updated_at = datetime.utcnow()

                session.commit()
                logger.info(
                    f"Updated signal: {ticker} {signal_type} on {signal_date} (confidence: {confidence})"
                )
            else:
                # Create new signal history record
                signal = SignalHistory(
                    ticker=ticker,
                    signal_date=signal_date,
                    signal_type=signal_type,
                    confidence=confidence,
                    entry_price=entry_price,
                    target_price=target_price,
                    stop_loss=stop_loss,
                    decision_tree=decision_tree or {},
                    indicators_snapshot=indicators_snapshot or {},
                    market_regime=market_regime,
                )

                session.add(signal)
                session.commit()
                logger.info(
                    f"Tracked signal: {ticker} {signal_type} on {signal_date} (confidence: {confidence})"
                )

            return True

        except Exception as e:
            logger.error(f"Error tracking signal for {ticker}: {str(e)}", exc_info=True)
            import contextlib

            with contextlib.suppress(Exception):
                session.rollback()
            return False

    def _evaluate_outcome(self, signal: SignalHistory, price_data: pd.DataFrame) -> dict[str, Any]:
        """Determine if signal was successful.

        For BUY signals:
        - Success: Price hit target before stop-loss
        - Failure: Price hit stop-loss before target
        - Partial: Moved favorably but didn't hit target

        For SELL signals:
        - Success: Price hit target (lower) before stop-loss (higher)
        - Failure: Price hit stop-loss before target
        - Partial: Moved favorably but didn't hit target

        Args:
            signal: SignalHistory record
            price_data: DataFrame with date index and OHLC columns

        Returns:
            Dict with outcome details:
                - outcome_date: Date outcome occurred
                - outcome_price: Price when outcome occurred
                - result: 'target_hit', 'stop_loss', 'expired', 'partial'
                - return_pct: Actual return percentage
        """
        try:
            if price_data.empty:
                return {
                    "outcome_date": None,
                    "outcome_price": None,
                    "result": "expired",
                    "return_pct": 0.0,
                }

            # Get high, low prices after signal date
            # Convert signal_date to Timestamp for proper comparison with DatetimeIndex
            signal_date_ts = pd.Timestamp(signal.signal_date)
            prices_after = price_data[price_data.index > signal_date_ts].copy()

            if prices_after.empty:
                return {
                    "outcome_date": None,
                    "outcome_price": None,
                    "result": "expired",
                    "return_pct": 0.0,
                }

            is_buy = signal.signal_type.upper() in ("BUY", "STRONG_BUY")

            # Check target and stop-loss hits
            for idx, row in prices_after.iterrows():
                high = float(row["high"])
                low = float(row["low"])
                entry = float(signal.entry_price)

                if is_buy:
                    # BUY signal
                    if signal.target_price and high >= float(signal.target_price):
                        return {
                            "outcome_date": idx.date() if hasattr(idx, "date") else idx,
                            "outcome_price": float(signal.target_price),
                            "result": "target_hit",
                            "return_pct": ((float(signal.target_price) - entry) / entry * 100),
                        }

                    if signal.stop_loss and low <= float(signal.stop_loss):
                        return {
                            "outcome_date": idx.date() if hasattr(idx, "date") else idx,
                            "outcome_price": float(signal.stop_loss),
                            "result": "stop_loss",
                            "return_pct": ((float(signal.stop_loss) - entry) / entry * 100),
                        }
                else:
                    # SELL signal
                    if signal.target_price and low <= float(signal.target_price):
                        return {
                            "outcome_date": idx.date() if hasattr(idx, "date") else idx,
                            "outcome_price": float(signal.target_price),
                            "result": "target_hit",
                            "return_pct": ((entry - float(signal.target_price)) / entry * 100),
                        }

                    if signal.stop_loss and high >= float(signal.stop_loss):
                        return {
                            "outcome_date": idx.date() if hasattr(idx, "date") else idx,
                            "outcome_price": float(signal.stop_loss),
                            "result": "stop_loss",
                            "return_pct": ((entry - float(signal.stop_loss)) / entry * 100),
                        }

            # Check if price moved favorably (partial outcome)
            if prices_after.empty:
                return {
                    "outcome_date": None,
                    "outcome_price": None,
                    "result": "expired",
                    "return_pct": 0.0,
                }

            last_close = float(prices_after.iloc[-1]["close"])
            entry = float(signal.entry_price)
            return_pct = (last_close - entry) / entry * 100

            if is_buy and return_pct > 0:
                return {
                    "outcome_date": (
                        prices_after.index[-1].date()
                        if hasattr(prices_after.index[-1], "date")
                        else prices_after.index[-1]
                    ),
                    "outcome_price": last_close,
                    "result": "partial",
                    "return_pct": return_pct,
                }
            elif not is_buy and return_pct < 0:
                return {
                    "outcome_date": (
                        prices_after.index[-1].date()
                        if hasattr(prices_after.index[-1], "date")
                        else prices_after.index[-1]
                    ),
                    "outcome_price": last_close,
                    "result": "partial",
                    "return_pct": abs(return_pct),
                }

            # Signal expired without target/stop-loss hit
            return {
                "outcome_date": (
                    prices_after.index[-1].date()
                    if hasattr(prices_after.index[-1], "date")
                    else prices_after.index[-1]
                ),
                "outcome_price": last_close,
                "result": "expired",
                "return_pct": return_pct,
            }

        except Exception as e:
            logger.error(f"Error evaluating outcome: {str(e)}", exc_info=True)
            return {
                "outcome_date": None,
                "outcome_price": None,
                "result": "error",
                "return_pct": 0.0,
            }

    def update_outcomes(self, lookback_days: int = 7) -> dict[str, Any]:
        """Update outcomes for all pending signals.

        Queries pending signals from N days ago, fetches price data since
        signal date, evaluates each outcome, and updates database.

        Args:
            lookback_days: Number of days to look back for pending signals (default: 7)

        Returns:
            Dict with update statistics:
                - total_signals: Number of signals processed
                - updated_count: Signals with outcomes updated
                - target_hit: Count of target_hit outcomes
                - stop_loss: Count of stop_loss outcomes
                - partial: Count of partial outcomes
                - expired: Count of expired outcomes
                - errors: Count of processing errors
        """
        try:
            session = self._get_session()

            # Calculate cutoff date
            cutoff_date = date.today() - timedelta(days=lookback_days)

            # Query pending signals from lookback period
            pending_signals = (
                session.query(SignalHistory)
                .filter(
                    SignalHistory.signal_date >= cutoff_date,
                    SignalHistory.outcome_result.is_(None),
                )
                .all()
            )

            stats = {
                "total_signals": len(pending_signals),
                "updated_count": 0,
                "target_hit": 0,
                "stop_loss": 0,
                "partial": 0,
                "expired": 0,
                "errors": 0,
            }

            for signal in pending_signals:
                try:
                    # Get stock data from GIBD from signal date onwards
                    stock_data = (
                        session.query(WsDseDailyPrice)
                        .filter(
                            WsDseDailyPrice.txn_scrip == signal.ticker,
                            WsDseDailyPrice.txn_date >= signal.signal_date,
                        )
                        .order_by(WsDseDailyPrice.txn_date)
                        .all()
                    )

                    if not stock_data:
                        stats["errors"] += 1
                        continue

                    # Convert to DataFrame for analysis
                    df_data = pd.DataFrame(
                        [
                            {
                                "date": sd.txn_date,
                                "open": float(sd.txn_open),
                                "high": float(sd.txn_high),
                                "low": float(sd.txn_low),
                                "close": float(sd.txn_close),
                                "volume": sd.txn_volume,
                            }
                            for sd in stock_data
                        ]
                    )
                    df_data.set_index("date", inplace=True)

                    # Evaluate outcome
                    outcome = self._evaluate_outcome(signal, df_data)

                    # Update signal in database
                    signal.outcome_date = outcome.get("outcome_date")
                    signal.outcome_price = outcome.get("outcome_price")
                    signal.outcome_result = outcome.get("result")
                    signal.return_pct = outcome.get("return_pct")
                    signal.updated_at = datetime.utcnow()

                    session.add(signal)

                    # Update statistics
                    stats["updated_count"] += 1
                    result_type = outcome.get("result")
                    if result_type in stats:
                        stats[result_type] += 1

                except Exception as e:
                    logger.error(f"Error processing signal {signal.id}: {str(e)}")
                    stats["errors"] += 1

            # Commit all updates
            session.commit()

            logger.info(f"Batch outcome update completed: {stats}")
            return stats

        except Exception as e:
            logger.error(f"Error in batch update_outcomes: {str(e)}", exc_info=True)
            return {
                "total_signals": 0,
                "updated_count": 0,
                "errors": 1,
            }

    def cleanup(self):
        """Clean up database session if created internally."""
        if self._managed_session:
            try:
                self._managed_session.close()
                self._managed_session = None
            except Exception as e:
                logger.error(f"Error cleaning up session: {str(e)}")

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.cleanup()
