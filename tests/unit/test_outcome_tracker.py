"""Unit tests for SignalOutcomeTracker.

Tests:
- Signal storage
- Outcome evaluation (success, failure, partial, expired)
- Batch outcome updates
- Edge cases (insufficient data, database errors)
"""

import pytest
from datetime import date, timedelta
from unittest.mock import MagicMock, patch

from src.backtesting.outcome_tracker import SignalOutcomeTracker
from src.database.models import SignalHistory, Scrip, StockData


class TestSignalOutcomeTracker:
    """Test cases for SignalOutcomeTracker."""

    @pytest.fixture
    def tracker(self):
        """Create tracker instance with mocked session."""
        return SignalOutcomeTracker(session=None)

    def test_initialization(self, tracker):
        """Test tracker initialization."""
        assert tracker is not None
        assert tracker.session is None
        assert tracker._session_context is None

    def test_track_signal_success(self, tracker):
        """Test successful signal tracking."""
        with patch.object(tracker, "_get_session") as mock_session:
            mock_db_session = MagicMock()
            mock_session.return_value = mock_db_session

            # Mock Scrip query
            mock_scrip = MagicMock()
            mock_scrip.id = 1
            mock_db_session.query().filter().first.return_value = mock_scrip

            result = tracker.track_signal(
                ticker="TEST",
                signal_date=date.today(),
                signal_type="BUY",
                confidence=0.85,
                entry_price=100.0,
                target_price=110.0,
                stop_loss=95.0,
            )

            assert result is True
            mock_db_session.add.assert_called_once()
            mock_db_session.commit.assert_called_once()

    def test_track_signal_scrip_not_found(self, tracker):
        """Test signal tracking with non-existent scrip."""
        with patch.object(tracker, "_get_session") as mock_session:
            mock_db_session = MagicMock()
            mock_session.return_value = mock_db_session
            mock_db_session.query().filter().first.return_value = None

            result = tracker.track_signal(
                ticker="NONEXISTENT",
                signal_date=date.today(),
                signal_type="BUY",
                confidence=0.85,
                entry_price=100.0,
            )

            assert result is False
            mock_db_session.add.assert_not_called()

    def test_track_signal_with_decision_tree(self, tracker):
        """Test signal tracking with decision tree."""
        with patch.object(tracker, "_get_session") as mock_session:
            mock_db_session = MagicMock()
            mock_session.return_value = mock_db_session

            mock_scrip = MagicMock()
            mock_scrip.id = 1
            mock_db_session.query().filter().first.return_value = mock_scrip

            decision_tree = {
                "rsi_score": 0.8,
                "macd_score": 0.7,
                "total_score": 0.75,
            }

            result = tracker.track_signal(
                ticker="TEST",
                signal_date=date.today(),
                signal_type="BUY",
                confidence=0.85,
                entry_price=100.0,
                decision_tree=decision_tree,
            )

            assert result is True
            call_args = mock_db_session.add.call_args[0][0]
            assert call_args.decision_tree == decision_tree

    def test_evaluate_outcome_target_hit_buy(self, tracker):
        """Test outcome evaluation when target is hit for BUY signal."""
        # Create mock signal
        signal = MagicMock()
        signal.signal_type = "BUY"
        signal.entry_price = 100.0
        signal.target_price = 110.0
        signal.stop_loss = 95.0
        signal.signal_date = date.today() - timedelta(days=5)

        # Create price data with target hit
        import pandas as pd
        price_data = pd.DataFrame(
            {
                "open": [100.0, 101.0, 105.0, 111.0],
                "high": [100.5, 102.0, 108.0, 112.0],
                "low": [99.5, 100.5, 104.0, 110.5],
                "close": [100.2, 101.5, 106.0, 111.0],
                "volume": [1000, 1100, 1200, 1300],
            },
            index=pd.date_range(start=signal.signal_date + timedelta(days=1), periods=4),
        )

        outcome = tracker._evaluate_outcome(signal, price_data)

        assert outcome["result"] == "target_hit"
        assert outcome["outcome_price"] == 110.0
        assert abs(outcome["return_pct"] - 10.0) < 0.01  # (110-100)/100 * 100

    def test_evaluate_outcome_stop_loss_hit(self, tracker):
        """Test outcome evaluation when stop-loss is hit."""
        signal = MagicMock()
        signal.signal_type = "BUY"
        signal.entry_price = 100.0
        signal.target_price = 110.0
        signal.stop_loss = 95.0
        signal.signal_date = date.today() - timedelta(days=5)

        import pandas as pd
        price_data = pd.DataFrame(
            {
                "open": [100.0, 99.0, 96.0, 98.0],
                "high": [100.5, 99.5, 97.0, 99.0],
                "low": [99.5, 98.5, 94.5, 97.0],
                "close": [99.2, 98.5, 95.5, 97.5],
                "volume": [1000, 1100, 1200, 1300],
            },
            index=pd.date_range(start=signal.signal_date + timedelta(days=1), periods=4),
        )

        outcome = tracker._evaluate_outcome(signal, price_data)

        assert outcome["result"] == "stop_loss"
        assert outcome["outcome_price"] == 95.0
        assert abs(outcome["return_pct"] - (-5.0)) < 0.01

    def test_evaluate_outcome_partial(self, tracker):
        """Test outcome evaluation for partial profit."""
        signal = MagicMock()
        signal.signal_type = "BUY"
        signal.entry_price = 100.0
        signal.target_price = 110.0
        signal.stop_loss = 95.0
        signal.signal_date = date.today() - timedelta(days=5)

        import pandas as pd
        price_data = pd.DataFrame(
            {
                "open": [100.0, 101.0, 102.0, 103.0],
                "high": [100.5, 101.5, 102.5, 103.5],
                "low": [99.5, 100.5, 101.5, 102.5],
                "close": [100.2, 101.5, 102.0, 103.0],
                "volume": [1000, 1100, 1200, 1300],
            },
            index=pd.date_range(start=signal.signal_date + timedelta(days=1), periods=4),
        )

        outcome = tracker._evaluate_outcome(signal, price_data)

        assert outcome["result"] == "partial"
        assert outcome["outcome_price"] == 103.0
        assert abs(outcome["return_pct"] - 3.0) < 0.01

    def test_evaluate_outcome_expired(self, tracker):
        """Test outcome evaluation when signal expires."""
        signal = MagicMock()
        signal.signal_type = "BUY"
        signal.entry_price = 100.0
        signal.target_price = 110.0
        signal.stop_loss = 95.0
        signal.signal_date = date.today() - timedelta(days=5)

        import pandas as pd
        price_data = pd.DataFrame(
            {
                "open": [100.0, 99.5, 100.5, 99.0],
                "high": [100.5, 99.8, 100.8, 99.5],
                "low": [99.5, 99.2, 100.2, 98.5],
                "close": [99.8, 99.2, 100.2, 98.8],
                "volume": [1000, 1100, 1200, 1300],
            },
            index=pd.date_range(start=signal.signal_date + timedelta(days=1), periods=4),
        )

        outcome = tracker._evaluate_outcome(signal, price_data)

        assert outcome["result"] == "expired"
        assert outcome["outcome_price"] == 98.8
        assert abs(outcome["return_pct"] - (-1.2)) < 0.1

    def test_evaluate_outcome_empty_data(self, tracker):
        """Test outcome evaluation with empty price data."""
        signal = MagicMock()
        signal.signal_type = "BUY"
        signal.entry_price = 100.0
        signal.target_price = 110.0
        signal.stop_loss = 95.0
        signal.signal_date = date.today()

        import pandas as pd
        price_data = pd.DataFrame()

        outcome = tracker._evaluate_outcome(signal, price_data)

        assert outcome["result"] == "expired"
        assert outcome["outcome_date"] is None
        assert outcome["return_pct"] == 0.0

    def test_update_outcomes(self, tracker):
        """Test batch outcome update."""
        with patch.object(tracker, "_get_session") as mock_session:
            mock_db_session = MagicMock()
            mock_session.return_value = mock_db_session

            # Mock pending signals
            signal1 = MagicMock()
            signal1.id = 1
            signal1.scrip_id = 1
            signal1.signal_date = date.today() - timedelta(days=3)
            signal1.signal_type = "BUY"
            signal1.entry_price = 100.0
            signal1.target_price = 110.0
            signal1.stop_loss = 95.0

            mock_db_session.query().filter().all.return_value = [signal1]

            # Mock stock data
            stock_data = []
            mock_db_session.query().filter().order_by().all.return_value = stock_data

            stats = tracker.update_outcomes(lookback_days=7)

            assert "total_signals" in stats
            assert "updated_count" in stats
            assert stats["total_signals"] == 1

    def test_context_manager(self, tracker):
        """Test tracker as context manager."""
        with tracker as t:
            assert t is tracker

    @patch("src.backtesting.outcome_tracker.logger")
    def test_error_handling(self, mock_logger, tracker):
        """Test error handling in outcome evaluation."""
        signal = MagicMock()
        signal.signal_type = "BUY"
        signal.entry_price = 100.0

        import pandas as pd
        price_data = pd.DataFrame()

        outcome = tracker._evaluate_outcome(signal, price_data)

        assert outcome["result"] == "expired"
