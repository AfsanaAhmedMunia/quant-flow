"""Unit tests for BacktestAnalyzer.

Tests:
- Performance metrics calculation
- Confidence-level analysis
- Sector breakdown
- Regime breakdown
- Report generation (JSON, Markdown, CSV)
"""

import pytest
from datetime import date, timedelta
from unittest.mock import MagicMock, patch
import json

from src.backtesting.analyzer import BacktestAnalyzer
from src.database.models import SignalHistory, Scrip


class TestBacktestAnalyzer:
    """Test cases for BacktestAnalyzer."""

    @pytest.fixture
    def analyzer(self):
        """Create analyzer instance."""
        return BacktestAnalyzer(session=None)

    def test_initialization(self, analyzer):
        """Test analyzer initialization."""
        assert analyzer is not None
        assert analyzer.session is None

    def test_analyze_performance_no_signals(self, analyzer):
        """Test performance analysis with no signals."""
        with patch.object(analyzer, "_get_session") as mock_session:
            mock_db_session = MagicMock()
            mock_session.return_value = mock_db_session
            mock_db_session.query().filter().all.return_value = []

            metrics = analyzer.analyze_performance(
                date.today() - timedelta(days=7), date.today()
            )

            assert metrics["total_signals"] == 0
            assert metrics["win_rate"] == 0.0
            assert metrics["avg_return"] == 0.0

    def test_analyze_performance_with_signals(self, analyzer):
        """Test performance analysis with signals."""
        with patch.object(analyzer, "_get_session") as mock_session:
            mock_db_session = MagicMock()
            mock_session.return_value = mock_db_session

            # Create mock signals
            signal1 = MagicMock()
            signal1.id = 1
            signal1.scrip_id = 1
            signal1.signal_date = date.today() - timedelta(days=5)
            signal1.signal_type = "BUY"
            signal1.confidence = 0.85
            signal1.entry_price = 100.0
            signal1.outcome_result = "target_hit"
            signal1.return_pct = 5.0
            signal1.market_regime = "bull"

            signal2 = MagicMock()
            signal2.id = 2
            signal2.scrip_id = 1
            signal2.signal_date = date.today() - timedelta(days=3)
            signal2.signal_type = "BUY"
            signal2.confidence = 0.70
            signal2.entry_price = 105.0
            signal2.outcome_result = "stop_loss"
            signal2.return_pct = -3.0
            signal2.market_regime = "bull"

            mock_db_session.query().filter().all.return_value = [signal1, signal2]

            # Mock scrip queries
            mock_scrip = MagicMock()
            mock_scrip.symbol = "TEST"
            mock_scrip.sector = "Technology"
            mock_db_session.query().filter_by().first.return_value = mock_scrip

            with patch.object(analyzer, "_signals_to_dataframe") as mock_df:
                import pandas as pd
                mock_df.return_value = pd.DataFrame(
                    {
                        "signal_id": [1, 2],
                        "ticker": ["TEST", "TEST"],
                        "signal_date": [
                            date.today() - timedelta(days=5),
                            date.today() - timedelta(days=3),
                        ],
                        "signal_type": ["BUY", "BUY"],
                        "confidence": [0.85, 0.70],
                        "entry_price": [100.0, 105.0],
                        "outcome_result": ["target_hit", "stop_loss"],
                        "return_pct": [5.0, -3.0],
                        "is_profitable": [True, False],
                        "sector": ["Technology", "Technology"],
                        "market_regime": ["bull", "bull"],
                    }
                )

                metrics = analyzer.analyze_performance(
                    date.today() - timedelta(days=7), date.today()
                )

                assert metrics["total_signals"] == 2
                assert metrics["profitable_signals"] == 1
                assert metrics["losing_signals"] == 1
                assert metrics["win_rate"] == 50.0
                assert abs(metrics["avg_return"] - 1.0) < 0.1

    def test_calculate_sharpe_ratio(self, analyzer):
        """Test Sharpe ratio calculation."""
        import numpy as np

        returns = np.array([1.0, 2.0, 3.0, -1.0, 2.0])
        sharpe = analyzer._calculate_sharpe_ratio(returns)

        assert sharpe != 0.0
        assert isinstance(sharpe, float)

    def test_calculate_sharpe_ratio_zero_std(self, analyzer):
        """Test Sharpe ratio with zero standard deviation."""
        import numpy as np

        returns = np.array([2.0, 2.0, 2.0, 2.0])
        sharpe = analyzer._calculate_sharpe_ratio(returns)

        assert sharpe == 0.0

    def test_calculate_max_drawdown(self, analyzer):
        """Test maximum drawdown calculation."""
        import numpy as np

        returns = np.array([1.0, 2.0, -3.0, 1.0, 2.0, -1.0])
        max_dd = analyzer._calculate_max_drawdown(returns)

        assert max_dd < 0
        assert isinstance(max_dd, float)

    def test_analyze_confidence_levels(self, analyzer):
        """Test confidence-level analysis."""
        import pandas as pd

        df = pd.DataFrame(
            {
                "confidence": [0.9, 0.75, 0.5, 0.85, 0.65, 0.45],
                "is_profitable": [True, True, False, True, False, False],
                "return_pct": [5.0, 3.0, -2.0, 4.0, -1.0, -2.0],
            }
        )

        breakdown = analyzer._analyze_confidence_levels(df)

        assert "high" in breakdown
        assert "medium" in breakdown
        assert "low" in breakdown
        assert breakdown["high"]["signal_count"] >= 0
        assert breakdown["medium"]["signal_count"] >= 0
        assert breakdown["low"]["signal_count"] >= 0

    def test_analyze_by_sector(self, analyzer):
        """Test sector analysis."""
        import pandas as pd

        df = pd.DataFrame(
            {
                "sector": ["Technology", "Technology", "Finance", "Finance"],
                "is_profitable": [True, True, True, False],
                "return_pct": [5.0, 3.0, 4.0, -2.0],
            }
        )

        breakdown = analyzer._analyze_by_sector(df, MagicMock())

        assert "Technology" in breakdown
        assert "Finance" in breakdown
        assert breakdown["Technology"]["signal_count"] == 2
        assert breakdown["Finance"]["signal_count"] == 2

    def test_analyze_by_regime(self, analyzer):
        """Test market regime analysis."""
        import pandas as pd

        df = pd.DataFrame(
            {
                "market_regime": ["bull", "bull", "bear", "bear"],
                "is_profitable": [True, True, False, False],
                "return_pct": [5.0, 3.0, -3.0, -2.0],
            }
        )

        breakdown = analyzer._analyze_by_regime(df, MagicMock())

        assert "bull" in breakdown
        assert "bear" in breakdown
        assert breakdown["bull"]["signal_count"] == 2
        assert breakdown["bear"]["signal_count"] == 2

    def test_generate_report_json(self, analyzer):
        """Test JSON report generation."""
        with patch.object(analyzer, "analyze_performance") as mock_analyze:
            mock_analyze.return_value = {
                "period": {"start_date": "2025-12-15", "end_date": "2025-12-22"},
                "total_signals": 10,
                "win_rate": 60.0,
                "avg_return": 2.5,
                "sharpe_ratio": 1.5,
                "max_drawdown": -5.0,
                "by_confidence": {},
                "by_sector": {},
                "by_regime": {},
            }

            report = analyzer.generate_report(
                date.today() - timedelta(days=7), date.today(), format_type="json"
            )

            # Verify it's valid JSON
            data = json.loads(report)
            assert data["total_signals"] == 10
            assert data["win_rate"] == 60.0

    def test_generate_report_markdown(self, analyzer):
        """Test Markdown report generation."""
        with patch.object(analyzer, "analyze_performance") as mock_analyze:
            mock_analyze.return_value = {
                "period": {"start_date": "2025-12-15", "end_date": "2025-12-22"},
                "total_signals": 10,
                "win_rate": 60.0,
                "avg_return": 2.5,
                "sharpe_ratio": 1.5,
                "max_drawdown": -5.0,
                "profitable_signals": 6,
                "losing_signals": 4,
                "median_return": 2.0,
                "std_return": 1.5,
                "by_confidence": {},
                "by_sector": {},
                "by_regime": {},
            }

            report = analyzer.generate_report(
                date.today() - timedelta(days=7), date.today(), format_type="markdown"
            )

            assert "# Signal Performance Report" in report
            assert "10" in report
            assert "60" in report

    def test_generate_report_csv(self, analyzer):
        """Test CSV report generation."""
        with patch.object(analyzer, "analyze_performance") as mock_analyze:
            mock_analyze.return_value = {
                "period": {"start_date": "2025-12-15", "end_date": "2025-12-22"},
                "total_signals": 10,
                "win_rate": 60.0,
                "avg_return": 2.5,
                "sharpe_ratio": 1.5,
                "max_drawdown": -5.0,
                "profitable_signals": 6,
                "losing_signals": 4,
                "median_return": 2.0,
                "std_return": 1.5,
                "by_confidence": {},
                "by_sector": {},
                "by_regime": {},
            }

            report = analyzer.generate_report(
                date.today() - timedelta(days=7), date.today(), format_type="csv"
            )

            assert "metric,value" in report
            assert "total_signals,10" in report
            assert "win_rate,60" in report

    def test_context_manager(self, analyzer):
        """Test analyzer as context manager."""
        with analyzer as a:
            assert a is analyzer

    @patch("src.backtesting.analyzer.logger")
    def test_error_handling(self, mock_logger, analyzer):
        """Test error handling in analysis."""
        with patch.object(analyzer, "_get_session") as mock_session:
            mock_session.side_effect = Exception("Database error")

            metrics = analyzer.analyze_performance(
                date.today() - timedelta(days=7), date.today()
            )

            assert "error" in metrics
