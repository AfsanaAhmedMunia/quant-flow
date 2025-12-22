"""Backtesting analyzer for signal performance analysis.

Analyzes historical signal performance and generates metrics including:
- Win rate, average return, Sharpe ratio, max drawdown
- Performance by confidence level
- Performance by sector
- Performance by market regime

Classes:
    BacktestAnalyzer: Main analyzer for signal performance
"""

import json
import logging
from datetime import date, timedelta
from typing import Any, Optional

import numpy as np
import pandas as pd
from sqlalchemy.orm import Session

from src.database.connection import get_db_context
from src.database.models import SignalHistory, Scrip, MarketRegime

logger = logging.getLogger(__name__)


class BacktestAnalyzer:
    """Analyze signal performance over date range.

    Metrics calculated:
    - Win rate (% of profitable signals)
    - Average return (mean return across all signals)
    - Sharpe ratio (risk-adjusted returns)
    - Max drawdown (largest peak-to-trough)
    - Performance by confidence level (high/medium/low bins)
    - Performance by sector
    - Performance by market regime
    """

    def __init__(self, session: Optional[Session] = None):
        """Initialize analyzer with optional database session.

        Args:
            session: SQLAlchemy session. If None, creates new context.
        """
        self.session = session
        self._session_context = None

    def _get_session(self) -> Session:
        """Get or create database session."""
        if self.session:
            return self.session
        if self._session_context is None:
            self._session_context = get_db_context()
            return self._session_context.__enter__()
        return self._session_context.__enter__()

    def analyze_performance(
        self, start_date: date, end_date: date
    ) -> dict[str, Any]:
        """Analyze signal performance over date range.

        Metrics:
        - Total signals, win rate, average return, Sharpe ratio, max drawdown
        - Performance by confidence (high/medium/low bins)
        - Performance by sector
        - Performance by regime (bull/bear/sideways)

        Args:
            start_date: Analysis start date
            end_date: Analysis end date

        Returns:
            Dict with performance metrics and breakdowns
        """
        try:
            session = self._get_session()

            # Query signals with outcomes in date range
            signals = (
                session.query(SignalHistory)
                .filter(
                    SignalHistory.signal_date >= start_date,
                    SignalHistory.signal_date <= end_date,
                    SignalHistory.outcome_result.isnot(None),
                )
                .all()
            )

            if not signals:
                return {
                    "period": {"start_date": str(start_date), "end_date": str(end_date)},
                    "total_signals": 0,
                    "win_rate": 0.0,
                    "avg_return": 0.0,
                    "sharpe_ratio": 0.0,
                    "max_drawdown": 0.0,
                    "by_confidence": {},
                    "by_sector": {},
                    "by_regime": {},
                }

            # Convert to DataFrame for easier analysis
            df_signals = self._signals_to_dataframe(signals, session)

            # Calculate overall metrics
            overall_metrics = self._calculate_overall_metrics(df_signals)

            # Calculate confidence-level breakdown
            confidence_breakdown = self._analyze_confidence_levels(df_signals)

            # Calculate sector breakdown
            sector_breakdown = self._analyze_by_sector(df_signals, session)

            # Calculate regime breakdown
            regime_breakdown = self._analyze_by_regime(df_signals, session)

            return {
                "period": {"start_date": str(start_date), "end_date": str(end_date)},
                **overall_metrics,
                "by_confidence": confidence_breakdown,
                "by_sector": sector_breakdown,
                "by_regime": regime_breakdown,
            }

        except Exception as e:
            logger.error(f"Error analyzing performance: {str(e)}", exc_info=True)
            return {
                "period": {"start_date": str(start_date), "end_date": str(end_date)},
                "error": str(e),
            }

    def _signals_to_dataframe(
        self, signals: list[SignalHistory], session: Session
    ) -> pd.DataFrame:
        """Convert signals to DataFrame for analysis.

        Args:
            signals: List of SignalHistory records
            session: Database session

        Returns:
            DataFrame with signal data
        """
        data = []

        for signal in signals:
            scrip = session.query(Scrip).filter_by(id=signal.scrip_id).first()

            return_pct = signal.return_pct or 0.0
            is_profitable = return_pct > 0

            data.append(
                {
                    "signal_id": signal.id,
                    "ticker": scrip.symbol if scrip else f"ID_{signal.scrip_id}",
                    "signal_date": signal.signal_date,
                    "signal_type": signal.signal_type,
                    "confidence": signal.confidence,
                    "entry_price": float(signal.entry_price),
                    "outcome_result": signal.outcome_result,
                    "return_pct": return_pct,
                    "is_profitable": is_profitable,
                    "sector": scrip.sector if scrip else "Unknown",
                    "market_regime": signal.market_regime or "Unknown",
                }
            )

        return pd.DataFrame(data)

    def _calculate_overall_metrics(self, df: pd.DataFrame) -> dict[str, Any]:
        """Calculate overall performance metrics.

        Args:
            df: DataFrame with signal data

        Returns:
            Dict with metrics
        """
        total_signals = len(df)
        profitable_count = (df["is_profitable"]).sum()
        win_rate = (profitable_count / total_signals * 100) if total_signals > 0 else 0.0

        returns = df["return_pct"].values
        avg_return = float(np.mean(returns)) if len(returns) > 0 else 0.0

        # Sharpe ratio (assuming risk-free rate = 0, daily periods)
        sharpe_ratio = self._calculate_sharpe_ratio(returns)

        # Max drawdown
        max_drawdown = self._calculate_max_drawdown(returns)

        return {
            "total_signals": int(total_signals),
            "profitable_signals": int(profitable_count),
            "losing_signals": int(total_signals - profitable_count),
            "win_rate": float(round(win_rate, 2)),
            "avg_return": float(round(avg_return, 2)),
            "median_return": float(round(float(np.median(returns)), 2)),
            "std_return": float(round(float(np.std(returns)), 2)),
            "min_return": float(round(float(np.min(returns)), 2)),
            "max_return": float(round(float(np.max(returns)), 2)),
            "sharpe_ratio": float(round(sharpe_ratio, 2)),
            "max_drawdown": float(round(max_drawdown, 2)),
        }

    def _calculate_sharpe_ratio(
        self, returns: np.ndarray, risk_free_rate: float = 0.0
    ) -> float:
        """Calculate Sharpe ratio.

        Args:
            returns: Array of returns
            risk_free_rate: Risk-free rate (default 0%)

        Returns:
            Sharpe ratio
        """
        if len(returns) < 2:
            return 0.0

        excess_returns = returns - risk_free_rate
        avg_excess = np.mean(excess_returns)
        std_excess = np.std(excess_returns)

        if std_excess == 0:
            return 0.0

        return avg_excess / std_excess

    def _calculate_max_drawdown(self, returns: np.ndarray) -> float:
        """Calculate maximum drawdown.

        Args:
            returns: Array of returns

        Returns:
            Maximum drawdown as percentage
        """
        if len(returns) == 0:
            return 0.0

        # Cumulative returns
        cumulative = np.cumprod(1 + returns / 100)
        running_max = np.maximum.accumulate(cumulative)

        # Drawdowns
        drawdown = (cumulative - running_max) / running_max * 100

        return float(np.min(drawdown)) if len(drawdown) > 0 else 0.0

    def _analyze_confidence_levels(self, df: pd.DataFrame) -> dict[str, Any]:
        """Analyze performance by confidence level bins.

        Bins:
        - High: confidence >= 0.8
        - Medium: 0.6 <= confidence < 0.8
        - Low: confidence < 0.6

        Args:
            df: DataFrame with signal data

        Returns:
            Dict with confidence breakdown
        """
        results = {}

        for bin_name, min_conf, max_conf in [
            ("high", 0.8, 1.0),
            ("medium", 0.6, 0.8),
            ("low", 0.0, 0.6),
        ]:
            bin_signals = df[(df["confidence"] >= min_conf) & (df["confidence"] < max_conf)]

            if len(bin_signals) == 0:
                results[bin_name] = {
                    "signal_count": 0,
                    "win_rate": 0.0,
                    "avg_return": 0.0,
                }
            else:
                profitable = (bin_signals["is_profitable"]).sum()
                win_rate = profitable / len(bin_signals) * 100
                avg_return = float(np.mean(bin_signals["return_pct"].values))

                results[bin_name] = {
                    "signal_count": int(len(bin_signals)),
                    "profitable": int(profitable),
                    "losing": int(len(bin_signals) - profitable),
                    "win_rate": float(round(win_rate, 2)),
                    "avg_return": float(round(avg_return, 2)),
                    "median_return": float(
                        round(float(np.median(bin_signals["return_pct"].values)), 2)
                    ),
                    "confidence_range": f"{min_conf}-{max_conf}",
                }

        return results

    def _analyze_by_sector(
        self, df: pd.DataFrame, session: Session
    ) -> dict[str, Any]:
        """Analyze performance by sector.

        Args:
            df: DataFrame with signal data
            session: Database session

        Returns:
            Dict with sector breakdown
        """
        results = {}

        for sector in df["sector"].unique():
            sector_signals = df[df["sector"] == sector]

            if len(sector_signals) == 0:
                continue

            profitable = (sector_signals["is_profitable"]).sum()
            win_rate = profitable / len(sector_signals) * 100
            avg_return = float(np.mean(sector_signals["return_pct"].values))

            results[sector] = {
                "signal_count": int(len(sector_signals)),
                "profitable": int(profitable),
                "losing": int(len(sector_signals) - profitable),
                "win_rate": float(round(win_rate, 2)),
                "avg_return": float(round(avg_return, 2)),
                "median_return": float(
                    round(float(np.median(sector_signals["return_pct"].values)), 2)
                ),
            }

        # Sort by signal count descending
        return dict(
            sorted(results.items(), key=lambda x: x[1]["signal_count"], reverse=True)
        )

    def _analyze_by_regime(
        self, df: pd.DataFrame, session: Session
    ) -> dict[str, Any]:
        """Analyze performance by market regime.

        Args:
            df: DataFrame with signal data
            session: Database session

        Returns:
            Dict with regime breakdown
        """
        results = {}

        for regime in df["market_regime"].unique():
            regime_signals = df[df["market_regime"] == regime]

            if len(regime_signals) == 0:
                continue

            profitable = (regime_signals["is_profitable"]).sum()
            win_rate = profitable / len(regime_signals) * 100
            avg_return = float(np.mean(regime_signals["return_pct"].values))

            results[regime] = {
                "signal_count": int(len(regime_signals)),
                "profitable": int(profitable),
                "losing": int(len(regime_signals) - profitable),
                "win_rate": float(round(win_rate, 2)),
                "avg_return": float(round(avg_return, 2)),
                "median_return": float(
                    round(float(np.median(regime_signals["return_pct"].values)), 2)
                ),
            }

        return results

    def generate_report(
        self, start_date: date, end_date: date, format_type: str = "json"
    ) -> str:
        """Generate backtest report in specified format.

        Formats:
        - json: JSON format
        - markdown: Markdown format for human review
        - csv: CSV summary (basic)

        Args:
            start_date: Analysis start date
            end_date: Analysis end date
            format_type: Report format (json, markdown, csv)

        Returns:
            Report string in specified format
        """
        try:
            metrics = self.analyze_performance(start_date, end_date)

            if format_type == "json":
                return json.dumps(metrics, indent=2, default=str)

            elif format_type == "markdown":
                return self._format_markdown_report(metrics)

            elif format_type == "csv":
                return self._format_csv_report(metrics)

            else:
                logger.warning(f"Unknown format type: {format_type}")
                return json.dumps(metrics, indent=2, default=str)

        except Exception as e:
            logger.error(f"Error generating report: {str(e)}", exc_info=True)
            return f"Error generating report: {str(e)}"

    def _format_markdown_report(self, metrics: dict[str, Any]) -> str:
        """Format metrics as Markdown report.

        Args:
            metrics: Performance metrics dict

        Returns:
            Markdown formatted report
        """
        report = f"""# Signal Performance Report
Generated: {date.today()}

## Period
- Start: {metrics['period']['start_date']}
- End: {metrics['period']['end_date']}

## Overall Metrics
- **Total Signals:** {metrics.get('total_signals', 0)}
- **Profitable Signals:** {metrics.get('profitable_signals', 0)}
- **Losing Signals:** {metrics.get('losing_signals', 0)}
- **Win Rate:** {metrics.get('win_rate', 0)}%
- **Average Return:** {metrics.get('avg_return', 0)}%
- **Median Return:** {metrics.get('median_return', 0)}%
- **Std Dev:** {metrics.get('std_return', 0)}%
- **Sharpe Ratio:** {metrics.get('sharpe_ratio', 0)}
- **Max Drawdown:** {metrics.get('max_drawdown', 0)}%

## Performance by Confidence Level
"""

        for conf_level, data in metrics.get("by_confidence", {}).items():
            report += f"""
### {conf_level.title()} Confidence ({data.get('confidence_range', 'N/A')})
- Signals: {data.get('signal_count', 0)}
- Win Rate: {data.get('win_rate', 0)}%
- Avg Return: {data.get('avg_return', 0)}%
"""

        report += "\n## Performance by Sector\n"
        for sector, data in metrics.get("by_sector", {}).items():
            report += f"""
### {sector}
- Signals: {data.get('signal_count', 0)}
- Win Rate: {data.get('win_rate', 0)}%
- Avg Return: {data.get('avg_return', 0)}%
"""

        report += "\n## Performance by Market Regime\n"
        for regime, data in metrics.get("by_regime", {}).items():
            report += f"""
### {regime.title()}
- Signals: {data.get('signal_count', 0)}
- Win Rate: {data.get('win_rate', 0)}%
- Avg Return: {data.get('avg_return', 0)}%
"""

        return report

    def _format_csv_report(self, metrics: dict[str, Any]) -> str:
        """Format metrics as CSV.

        Args:
            metrics: Performance metrics dict

        Returns:
            CSV formatted report
        """
        lines = [
            "metric,value",
            f"period_start,{metrics['period']['start_date']}",
            f"period_end,{metrics['period']['end_date']}",
            f"total_signals,{metrics.get('total_signals', 0)}",
            f"win_rate,{metrics.get('win_rate', 0)}",
            f"avg_return,{metrics.get('avg_return', 0)}",
            f"sharpe_ratio,{metrics.get('sharpe_ratio', 0)}",
            f"max_drawdown,{metrics.get('max_drawdown', 0)}",
        ]

        return "\n".join(lines)

    def cleanup(self):
        """Clean up database session if created internally."""
        if self._session_context:
            try:
                self._session_context.__exit__(None, None, None)
            except Exception as e:
                logger.error(f"Error cleaning up session: {str(e)}")

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.cleanup()
