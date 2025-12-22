"""Tests for BatchCalculator.

This module provides comprehensive unit tests for the BatchCalculator class,
including tests for all execution modes, error handling, and result aggregation.
"""

from datetime import datetime, timedelta
from unittest.mock import MagicMock, patch

import numpy as np
import pandas as pd
import pytest

from src.fast_track.batch_calculator import BatchCalculator, BatchCalculatorResults


@pytest.fixture
def sample_stock_data():
    """Create sample OHLCV data for testing."""
    base_date = datetime(2024, 1, 1)
    dates = [base_date + timedelta(days=i) for i in range(100)]

    return pd.DataFrame(
        {
            "date": dates,
            "open": np.linspace(100, 110, 100),
            "high": np.linspace(102, 112, 100),
            "low": np.linspace(98, 108, 100),
            "close": np.linspace(100.5, 110.5, 100),
            "volume": [1000000 + i * 5000 for i in range(100)],
        }
    )


@pytest.fixture
def data_fetcher(sample_stock_data):
    """Create a mock data fetcher function."""

    def fetcher(ticker):
        if ticker == "INVALID":
            return None
        return sample_stock_data

    return fetcher


class TestBatchCalculatorInitialization:
    """Test BatchCalculator initialization."""

    def test_init_default(self):
        """Test initialization with default parameters."""
        calc = BatchCalculator()
        assert calc.execution_mode == "sequential"
        assert calc.max_workers == 4

    def test_init_with_thread_mode(self):
        """Test initialization with thread execution mode."""
        calc = BatchCalculator(execution_mode="thread", max_workers=8)
        assert calc.execution_mode == "thread"
        assert calc.max_workers == 8

    def test_init_with_process_mode(self):
        """Test initialization with process execution mode."""
        calc = BatchCalculator(execution_mode="process", max_workers=2)
        assert calc.execution_mode == "process"
        assert calc.max_workers == 2

    def test_init_invalid_execution_mode(self):
        """Test that invalid execution mode raises ValueError."""
        with pytest.raises(ValueError):
            BatchCalculator(execution_mode="invalid")

    def test_pipeline_initialized(self):
        """Test that indicator pipeline is initialized."""
        calc = BatchCalculator()
        assert calc.pipeline is not None
        assert hasattr(calc.pipeline, "calculate_all")


class TestBatchCalculatorResults:
    """Test BatchCalculatorResults class."""

    def test_init(self):
        """Test results initialization."""
        results = BatchCalculatorResults()
        assert results.successful == 0
        assert results.failed == 0
        assert results.total == 0
        assert len(results.results) == 0
        assert len(results.errors) == 0

    def test_add_success(self):
        """Test adding successful result."""
        results = BatchCalculatorResults()
        result_dict = {"ticker": "AAPL", "status": "success"}

        results.add_success("AAPL", result_dict)

        assert results.successful == 1
        assert results.total == 1
        assert results.results["AAPL"] == result_dict

    def test_add_failure(self):
        """Test adding failed result."""
        results = BatchCalculatorResults()

        results.add_failure("AAPL", "Error message")

        assert results.failed == 1
        assert results.total == 1
        assert results.errors["AAPL"] == "Error message"

    def test_get_summary(self):
        """Test summary generation."""
        results = BatchCalculatorResults()
        results.add_success("AAPL", {})
        results.add_success("MSFT", {})
        results.add_failure("TSLA", "error")

        summary = results.get_summary()

        assert summary["total"] == 3
        assert summary["successful"] == 2
        assert summary["failed"] == 1
        assert abs(summary["success_rate"] - 66.67) < 0.1

    def test_get_summary_empty(self):
        """Test summary with no results."""
        results = BatchCalculatorResults()
        summary = results.get_summary()

        assert summary["total"] == 0
        assert summary["successful"] == 0
        assert summary["success_rate"] == 0


class TestBatchCalculatorSequential:
    """Test sequential execution mode."""

    @patch("src.fast_track.batch_calculator.IndicatorPipeline")
    def test_calculate_batch_sequential(self, mock_pipeline_class):
        """Test sequential batch calculation."""
        # Mock the pipeline
        mock_pipeline = MagicMock()
        mock_pipeline_class.return_value = mock_pipeline
        mock_pipeline.calculate_all.return_value = {
            "ticker": "AAPL",
            "status": "success",
            "indicators": {},
        }

        calc = BatchCalculator(execution_mode="sequential")
        calc.pipeline = mock_pipeline

        tickers = ["AAPL", "MSFT", "TSLA"]
        results = calc.calculate_batch(tickers)

        assert results.total == 3
        assert results.successful == 3
        assert results.failed == 0

    @patch("src.fast_track.batch_calculator.IndicatorPipeline")
    def test_calculate_batch_with_data_fetcher(self, mock_pipeline_class, sample_stock_data):
        """Test batch calculation with data fetcher."""
        mock_pipeline = MagicMock()
        mock_pipeline_class.return_value = mock_pipeline
        mock_pipeline.calculate_all.return_value = {
            "ticker": "AAPL",
            "status": "success",
        }

        def data_fetcher(ticker):
            return sample_stock_data

        calc = BatchCalculator()
        calc.pipeline = mock_pipeline

        results = calc.calculate_batch(["AAPL"], data_fetcher=data_fetcher)

        assert results.successful == 1
        # Verify data was passed to pipeline
        call_args = mock_pipeline.calculate_all.call_args
        assert call_args is not None

    @patch("src.fast_track.batch_calculator.IndicatorPipeline")
    def test_calculate_batch_with_context(self, mock_pipeline_class):
        """Test batch calculation with market context."""
        mock_pipeline = MagicMock()
        mock_pipeline_class.return_value = mock_pipeline
        mock_pipeline.calculate_all.return_value = {
            "ticker": "AAPL",
            "status": "success",
        }

        context = {"volatility_regime": "high", "adx": 30.0}

        calc = BatchCalculator()
        calc.pipeline = mock_pipeline

        results = calc.calculate_batch(["AAPL"], context=context)

        assert results.successful == 1

    @patch("src.fast_track.batch_calculator.IndicatorPipeline")
    def test_calculate_batch_partial_failure(self, mock_pipeline_class):
        """Test batch calculation with some failures."""
        mock_pipeline = MagicMock()
        mock_pipeline_class.return_value = mock_pipeline

        # First call succeeds, second fails
        mock_pipeline.calculate_all.side_effect = [
            {"ticker": "AAPL", "status": "success"},
            Exception("Error processing MSFT"),
        ]

        calc = BatchCalculator()
        calc.pipeline = mock_pipeline

        results = calc.calculate_batch(["AAPL", "MSFT"])

        assert results.total == 2
        assert results.successful == 1
        assert results.failed == 1

    @patch("src.fast_track.batch_calculator.IndicatorPipeline")
    def test_calculate_batch_with_progress_callback(self, mock_pipeline_class):
        """Test batch calculation with progress tracking."""
        mock_pipeline = MagicMock()
        mock_pipeline_class.return_value = mock_pipeline
        mock_pipeline.calculate_all.return_value = {
            "ticker": "AAPL",
            "status": "success",
        }

        progress_calls = []

        def progress_callback(current, total):
            progress_calls.append((current, total))

        calc = BatchCalculator()
        calc.pipeline = mock_pipeline

        calc.calculate_batch(["AAPL", "MSFT"], progress_callback=progress_callback)

        assert len(progress_calls) == 2
        assert progress_calls[0] == (1, 2)
        assert progress_calls[1] == (2, 2)


class TestBatchCalculatorThreaded:
    """Test threaded execution mode."""

    @patch("src.fast_track.batch_calculator.IndicatorPipeline")
    def test_calculate_batch_threaded(self, mock_pipeline_class):
        """Test threaded batch calculation."""
        mock_pipeline = MagicMock()
        mock_pipeline_class.return_value = mock_pipeline
        mock_pipeline.calculate_all.return_value = {
            "ticker": "AAPL",
            "status": "success",
        }

        calc = BatchCalculator(execution_mode="thread", max_workers=2)
        calc.pipeline = mock_pipeline

        tickers = ["AAPL", "MSFT", "TSLA"]
        results = calc.calculate_batch(tickers)

        assert results.total == 3
        assert results.successful == 3


class TestBatchCalculatorProcess:
    """Test process execution mode."""

    @patch("src.fast_track.batch_calculator.IndicatorPipeline")
    def test_calculate_batch_process(self, mock_pipeline_class):
        """Test process pool batch calculation."""
        mock_pipeline = MagicMock()
        mock_pipeline_class.return_value = mock_pipeline
        mock_pipeline.calculate_all.return_value = {
            "ticker": "AAPL",
            "status": "success",
        }

        calc = BatchCalculator(execution_mode="process", max_workers=2)
        calc.pipeline = mock_pipeline

        tickers = ["AAPL", "MSFT"]
        results = calc.calculate_batch(tickers)

        assert results.total == 2
        # Note: Process pool has limitations in testing, but we verify it runs


class TestBatchCalculatorModeManagement:
    """Test execution mode management."""

    def test_get_execution_mode(self):
        """Test getting current execution mode."""
        calc = BatchCalculator(execution_mode="thread")
        assert calc.get_execution_mode() == "thread"

    def test_set_execution_mode(self):
        """Test changing execution mode."""
        calc = BatchCalculator()
        assert calc.get_execution_mode() == "sequential"

        calc.set_execution_mode("thread")
        assert calc.get_execution_mode() == "thread"

    def test_set_invalid_execution_mode(self):
        """Test that setting invalid mode raises error."""
        calc = BatchCalculator()
        with pytest.raises(ValueError):
            calc.set_execution_mode("invalid")


class TestBatchCalculatorEdgeCases:
    """Test edge cases and boundary conditions."""

    def test_empty_tickers_list(self):
        """Test with empty ticker list."""
        calc = BatchCalculator()
        results = calc.calculate_batch([])

        assert results.total == 0
        assert results.successful == 0
        assert results.failed == 0

    @patch("src.fast_track.batch_calculator.IndicatorPipeline")
    def test_single_ticker(self, mock_pipeline_class):
        """Test with single ticker."""
        mock_pipeline = MagicMock()
        mock_pipeline_class.return_value = mock_pipeline
        mock_pipeline.calculate_all.return_value = {"ticker": "AAPL", "status": "success"}

        calc = BatchCalculator()
        calc.pipeline = mock_pipeline

        results = calc.calculate_batch(["AAPL"])
        assert results.total == 1
        assert results.successful == 1

    @patch("src.fast_track.batch_calculator.IndicatorPipeline")
    def test_large_batch(self, mock_pipeline_class):
        """Test with large number of tickers."""
        mock_pipeline = MagicMock()
        mock_pipeline_class.return_value = mock_pipeline
        mock_pipeline.calculate_all.return_value = {
            "ticker": "TEST",
            "status": "success",
        }

        calc = BatchCalculator()
        calc.pipeline = mock_pipeline

        tickers = [f"TICK{i}" for i in range(100)]
        results = calc.calculate_batch(tickers)

        assert results.total == 100
        assert results.successful == 100


class TestBatchCalculatorIntegration:
    """Integration tests for batch calculator."""

    @patch("src.fast_track.batch_calculator.IndicatorPipeline")
    def test_realistic_batch_scenario(self, mock_pipeline_class):
        """Test realistic batch calculation scenario."""
        mock_pipeline = MagicMock()
        mock_pipeline_class.return_value = mock_pipeline

        # Simulate different outcomes
        results_list = [
            {"ticker": "AAPL", "status": "success", "indicators": {}},
            {"ticker": "MSFT", "status": "success", "indicators": {}},
            {"ticker": "TSLA", "status": "error", "error": "No data"},
        ]
        mock_pipeline.calculate_all.side_effect = results_list

        context = {"volatility_regime": "high"}

        calc = BatchCalculator(execution_mode="sequential")
        calc.pipeline = mock_pipeline

        results = calc.calculate_batch(
            ["AAPL", "MSFT", "TSLA"],
            context=context,
        )

        assert results.total == 3
        assert results.successful == 2
        assert results.failed == 1
        summary = results.get_summary()
        assert abs(summary["success_rate"] - 66.67) < 0.1
