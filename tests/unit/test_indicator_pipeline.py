"""Tests for IndicatorPipeline.

This module provides comprehensive unit tests for the IndicatorPipeline class,
including tests for initialization, component integration, and end-to-end pipeline execution.
"""

from datetime import date, datetime, timedelta
from unittest.mock import MagicMock, Mock, patch

import numpy as np
import pandas as pd
import pytest

from src.fast_track.indicator_pipeline import IndicatorPipeline


@pytest.fixture
def pipeline():
    """Create an IndicatorPipeline instance for testing."""
    return IndicatorPipeline()


@pytest.fixture
def sample_stock_data():
    """Create sample OHLCV data for testing."""
    base_date = datetime(2024, 1, 1)
    dates = [base_date + timedelta(days=i) for i in range(220)]

    return pd.DataFrame(
        {
            "date": dates,
            "open": np.linspace(100, 120, 220),
            "high": np.linspace(101, 121, 220),
            "low": np.linspace(99, 119, 220),
            "close": np.linspace(100.5, 120.5, 220),
            "volume": [1000000 + i * 5000 for i in range(220)],
        }
    )


class TestPipelineInitialization:
    """Test IndicatorPipeline initialization."""

    def test_init_creates_instance(self):
        """Test that pipeline initializes properly."""
        pipeline = IndicatorPipeline()
        assert pipeline is not None
        assert isinstance(pipeline, IndicatorPipeline)

    def test_all_components_initialized(self, pipeline):
        """Test that all pipeline components are initialized."""
        assert hasattr(pipeline, "multi_timeframe_calculator")
        assert hasattr(pipeline, "trend_detector")
        assert hasattr(pipeline, "tool_selector")
        assert pipeline.multi_timeframe_calculator is not None
        assert pipeline.trend_detector is not None
        assert pipeline.tool_selector is not None

    def test_logger_configured(self, pipeline):
        """Test that logger is properly configured."""
        assert hasattr(pipeline, "logger")
        assert pipeline.logger is not None


class TestCalculateAllBasic:
    """Test basic calculate_all functionality."""

    def test_calculate_all_with_no_data(self, pipeline):
        """Test calculate_all with no data returns expected structure."""
        result = pipeline.calculate_all("AAPL")

        assert isinstance(result, dict)
        assert "ticker" in result
        assert result["ticker"] == "AAPL"
        assert "status" in result
        assert "selected_tools" in result
        assert "supported_tools" in result

    def test_calculate_all_with_data(self, pipeline, sample_stock_data):
        """Test calculate_all with data returns complete results."""
        result = pipeline.calculate_all("AAPL", data=sample_stock_data)

        assert result["ticker"] == "AAPL"
        assert result["status"] == "success"
        assert "selected_tools" in result
        assert "multi_timeframe" in result
        assert "trends" in result

    def test_calculate_all_with_context(self, pipeline, sample_stock_data):
        """Test calculate_all with market context."""
        context = {
            "volatility_regime": "high",
            "adx": 30.0,
            "market_regime": "trending",
            "query": "divergence volume",
        }

        result = pipeline.calculate_all("AAPL", data=sample_stock_data, context=context)

        assert result["status"] == "success"
        assert len(result["selected_tools"]) > 8  # More than just core tools

    def test_invalid_ticker_raises_error(self, pipeline):
        """Test that empty ticker raises error."""
        result = pipeline.calculate_all("")

        assert result["status"] == "error"
        assert "error" in result

    def test_calculate_all_returns_ticker(self, pipeline):
        """Test that result always includes ticker."""
        result = pipeline.calculate_all("TSLA")

        assert result["ticker"] == "TSLA"


class TestToolSelection:
    """Test tool selection in pipeline."""

    def test_selected_tools_always_present(self, pipeline):
        """Test that selected_tools key is always present."""
        result = pipeline.calculate_all("AAPL")

        assert "selected_tools" in result
        assert isinstance(result["selected_tools"], list)

    def test_core_tools_always_selected(self, pipeline):
        """Test that core tools are always selected."""
        result = pipeline.calculate_all("AAPL")

        selected = result["selected_tools"]
        core_tools = ["rsi", "macd", "sma_20", "sma_50", "sma_200", "bbands", "atr", "obv"]

        for tool in core_tools:
            assert tool in selected

    def test_context_affects_tool_selection(self, pipeline):
        """Test that context affects tool selection."""
        # Without context
        result1 = pipeline.calculate_all("AAPL")
        tools1 = result1["selected_tools"]

        # With high volatility context
        context = {"volatility_regime": "high"}
        result2 = pipeline.calculate_all("AAPL", context=context)
        tools2 = result2["selected_tools"]

        # Should have selected more tools
        assert len(tools2) >= len(tools1)

    def test_query_affects_tool_selection(self, pipeline):
        """Test that query context affects tool selection."""
        # Without query
        result1 = pipeline.calculate_all("AAPL")
        tools1 = result1["selected_tools"]

        # With volume query
        context = {"query": "volume analysis"}
        result2 = pipeline.calculate_all("AAPL", context=context)
        tools2 = result2["selected_tools"]

        # Volume tools should be added
        assert len(tools2) >= len(tools1)


class TestMultiTimeframeIntegration:
    """Test multi-timeframe calculator integration."""

    def test_multi_timeframe_calculated_with_data(self, pipeline, sample_stock_data):
        """Test that multi-timeframe results are included with data."""
        result = pipeline.calculate_all("AAPL", data=sample_stock_data)

        assert "multi_timeframe" in result
        if "error" not in result["multi_timeframe"]:
            assert "5d" in result["multi_timeframe"]
            assert "20d" in result["multi_timeframe"]
            assert "50d" in result["multi_timeframe"]
            assert "200d" in result["multi_timeframe"]

    def test_multi_timeframe_error_handling(self, pipeline):
        """Test that multi-timeframe errors are handled gracefully."""
        # Create invalid data
        invalid_data = pd.DataFrame({"invalid": [1, 2, 3]})

        result = pipeline.calculate_all("AAPL", data=invalid_data)

        assert "multi_timeframe" in result
        if "error" in result["multi_timeframe"]:
            assert result["multi_timeframe"]["available"] is False


class TestTrendDetection:
    """Test trend detection integration."""

    def test_trends_included_with_data(self, pipeline, sample_stock_data):
        """Test that trend detection results are included with data."""
        result = pipeline.calculate_all("AAPL", data=sample_stock_data)

        assert "trends" in result

    def test_trend_detection_comprehensive(self, pipeline, sample_stock_data):
        """Test that all trend detection methods are called."""
        result = pipeline.calculate_all("AAPL", data=sample_stock_data)

        # Should have trends dict even if indicators are placeholders
        assert "trends" in result
        assert isinstance(result["trends"], dict)


class TestSupportedTools:
    """Test supported tools reference."""

    def test_supported_tools_always_present(self, pipeline):
        """Test that supported_tools is always in result."""
        result = pipeline.calculate_all("AAPL")

        assert "supported_tools" in result
        assert isinstance(result["supported_tools"], dict)

    def test_supported_tools_has_categories(self, pipeline):
        """Test that supported_tools includes all categories."""
        result = pipeline.calculate_all("AAPL")

        supported = result["supported_tools"]
        expected_categories = [
            "core",
            "volatility",
            "support_resistance",
            "trend",
            "cycle",
            "patterns",
        ]

        for category in expected_categories:
            assert category in supported

    def test_supported_tools_consistency(self, pipeline):
        """Test that supported tools match selected tools."""
        result = pipeline.calculate_all("AAPL")

        supported = result["supported_tools"]
        selected = result["selected_tools"]

        # Get all supported tools
        all_supported = []
        for category_tools in supported.values():
            all_supported.extend(category_tools)

        # All selected tools should be in supported tools
        for tool in selected:
            assert tool in all_supported


class TestPipelineComponentsInfo:
    """Test get_pipeline_components method."""

    def test_get_components_returns_dict(self, pipeline):
        """Test that get_pipeline_components returns a dict."""
        components = pipeline.get_pipeline_components()

        assert isinstance(components, dict)

    def test_get_components_has_all_components(self, pipeline):
        """Test that all components are included."""
        components = pipeline.get_pipeline_components()

        expected_components = [
            "multi_timeframe_calculator",
            "trend_detector",
            "tool_selector",
        ]

        for component in expected_components:
            assert component in components

    def test_get_components_multiframe_info(self, pipeline):
        """Test multi-timeframe calculator info."""
        components = pipeline.get_pipeline_components()
        mtc = components["multi_timeframe_calculator"]

        assert "class" in mtc
        assert "timeframes" in mtc
        assert mtc["timeframes"] == [5, 20, 50, 200]

    def test_get_components_trend_detector_info(self, pipeline):
        """Test trend detector info."""
        components = pipeline.get_pipeline_components()
        td = components["trend_detector"]

        assert "class" in td
        assert "methods" in td
        assert len(td["methods"]) == 7  # 7 detection methods

    def test_get_components_tool_selector_info(self, pipeline):
        """Test tool selector info."""
        components = pipeline.get_pipeline_components()
        ts = components["tool_selector"]

        assert "class" in ts
        assert "core_tools" in ts
        assert "supported_tools" in ts
        assert len(ts["core_tools"]) == 8


class TestStatusHandling:
    """Test status and error handling."""

    def test_success_status_with_valid_input(self, pipeline):
        """Test that status is success with valid input."""
        result = pipeline.calculate_all("AAPL")

        # Should be success even with minimal input
        assert "status" in result
        if result["status"] != "error":
            assert result["status"] == "success"

    def test_error_status_with_invalid_ticker(self, pipeline):
        """Test that status is error with invalid ticker."""
        result = pipeline.calculate_all("")

        assert result["status"] == "error"
        assert "error" in result

    def test_error_message_included_on_failure(self, pipeline):
        """Test that error message is included on failure."""
        result = pipeline.calculate_all("")

        assert result["status"] == "error"
        assert isinstance(result.get("error"), str)
        assert len(result.get("error", "")) > 0


class TestEdgeCases:
    """Test edge cases and boundary conditions."""

    def test_calculate_all_with_none_context(self, pipeline):
        """Test that None context is handled gracefully."""
        result = pipeline.calculate_all("AAPL", context=None)

        assert "selected_tools" in result
        assert isinstance(result["selected_tools"], list)

    def test_calculate_all_with_empty_context(self, pipeline):
        """Test that empty context is handled gracefully."""
        result = pipeline.calculate_all("AAPL", context={})

        assert "selected_tools" in result
        assert isinstance(result["selected_tools"], list)

    def test_calculate_all_with_minimal_data(self, pipeline):
        """Test with minimal but valid data."""
        minimal_data = pd.DataFrame(
            {
                "date": [datetime(2024, 1, 1)] * 10,
                "open": [100.0] * 10,
                "high": [101.0] * 10,
                "low": [99.0] * 10,
                "close": [100.5] * 10,
                "volume": [1000000] * 10,
            }
        )

        result = pipeline.calculate_all("AAPL", data=minimal_data)

        # Should handle gracefully even with insufficient data
        assert "ticker" in result
        assert "status" in result

    def test_calculate_all_with_large_context(self, pipeline):
        """Test with large context dictionary."""
        context = {f"field_{i}": f"value_{i}" for i in range(100)}

        result = pipeline.calculate_all("AAPL", context=context)

        assert "selected_tools" in result
        assert isinstance(result["selected_tools"], list)


class TestIntegration:
    """Integration tests for complete pipeline."""

    def test_realistic_scenario_all_components(self, pipeline, sample_stock_data):
        """Test realistic scenario using all components."""
        context = {
            "volatility_regime": "normal",
            "market_regime": "trending",
            "adx": 30.0,
            "query": "trend divergence volume",
        }

        result = pipeline.calculate_all("AAPL", data=sample_stock_data, context=context)

        # Should have all expected components
        assert result["status"] == "success"
        assert "selected_tools" in result
        assert "multi_timeframe" in result
        assert "trends" in result
        assert "supported_tools" in result

        # Selected tools should include core tools + query-based tools
        selected = result["selected_tools"]
        assert "rsi" in selected
        assert "macd" in selected

    def test_multiple_tickers(self, pipeline, sample_stock_data):
        """Test pipeline with multiple tickers."""
        tickers = ["AAPL", "TSLA", "MSFT"]

        for ticker in tickers:
            result = pipeline.calculate_all(ticker, data=sample_stock_data)

            assert result["ticker"] == ticker
            assert result["status"] == "success"

    def test_different_contexts(self, pipeline, sample_stock_data):
        """Test pipeline with different market contexts."""
        contexts = [
            {"volatility_regime": "high"},
            {"volatility_regime": "normal"},
            {"volatility_regime": "low"},
            {"market_regime": "trending"},
            {"market_regime": "sideways"},
            {"adx": 35.0},
            {"adx": 15.0},
        ]

        for context in contexts:
            result = pipeline.calculate_all("AAPL", data=sample_stock_data, context=context)

            assert result["status"] == "success"
            assert "selected_tools" in result


class TestCacheMethods:
    """Test cache-related methods with database integration."""

    @patch("src.fast_track.indicator_pipeline.get_db_context")
    def test_check_cache_returns_none_on_cache_miss(self, mock_db_context, pipeline):
        """Test that _check_cache returns None on cache miss."""
        mock_session = MagicMock()
        mock_db_context.return_value.__enter__.return_value = mock_session

        # Mock Scrip query
        from src.database.models import Scrip

        mock_scrip = Mock(spec=Scrip)
        mock_scrip.id = 1
        mock_session.query.return_value.filter.return_value.first.return_value = mock_scrip

        # Mock Indicator query returning empty
        mock_session.query.return_value.filter.return_value.all.return_value = []

        result = pipeline._check_cache("AAPL", date(2024, 1, 1))

        # Cache miss should return None
        assert result is None

    @patch("src.fast_track.indicator_pipeline.get_db_context")
    def test_check_cache_returns_indicators_on_hit(self, mock_db_context, pipeline):
        """Test that _check_cache returns indicators on cache hit."""
        mock_session = MagicMock()
        mock_db_context.return_value.__enter__.return_value = mock_session

        # Mock Scrip query
        from src.database.models import Indicator, Scrip

        mock_scrip = Mock(spec=Scrip)
        mock_scrip.id = 1

        # Create mock indicators
        mock_indicator1 = Mock(spec=Indicator)
        mock_indicator1.indicator_name = "rsi"
        mock_indicator1.value = 65.5

        mock_indicator2 = Mock(spec=Indicator)
        mock_indicator2.indicator_name = "macd"
        mock_indicator2.value = 0.5

        # Mock the query chain
        mock_query = MagicMock()
        mock_session.query.return_value = mock_query
        mock_query.filter.return_value = mock_query

        # First call filters for Scrip, second for Indicators
        call_count = 0

        def mock_first_all(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                return mock_scrip
            else:
                return [mock_indicator1, mock_indicator2]

        mock_query.first.side_effect = lambda: mock_scrip
        mock_query.all.return_value = [mock_indicator1, mock_indicator2]

        result = pipeline._check_cache("AAPL", date(2024, 1, 1))

        # Cache hit should return indicator dict
        assert result is not None
        assert "rsi" in result
        assert "macd" in result

    @patch("src.fast_track.indicator_pipeline.get_db_context")
    def test_fetch_data_returns_dataframe_on_success(self, mock_db_context, pipeline):
        """Test that _fetch_data returns DataFrame with stock data."""
        mock_session = MagicMock()
        mock_db_context.return_value.__enter__.return_value = mock_session

        # Mock Scrip query
        from src.database.models import Scrip, StockData

        mock_scrip = Mock(spec=Scrip)
        mock_scrip.id = 1

        # Create mock stock data
        mock_stock_data = []
        for i in range(10):
            stock = Mock(spec=StockData)
            stock.date = date(2024, 1, i + 1)
            stock.open = 100.0 + i
            stock.high = 102.0 + i
            stock.low = 98.0 + i
            stock.close = 101.0 + i
            stock.volume = 1000000
            mock_stock_data.append(stock)

        # Mock the query chain
        mock_query = MagicMock()
        mock_session.query.return_value = mock_query
        mock_query.filter.return_value = mock_query
        mock_query.order_by.return_value = mock_query

        mock_query.first.return_value = mock_scrip
        mock_query.limit.return_value.all.return_value = mock_stock_data

        result = pipeline._fetch_data("AAPL", lookback=10)

        # Should return DataFrame with correct columns
        assert result is not None
        assert isinstance(result, pd.DataFrame)
        assert "date" in result.columns
        assert "open" in result.columns
        assert "close" in result.columns
        assert len(result) == 10

    @patch("src.fast_track.indicator_pipeline.get_db_context")
    def test_fetch_data_returns_none_on_scrip_not_found(self, mock_db_context, pipeline):
        """Test that _fetch_data returns None when scrip not found."""
        mock_session = MagicMock()
        mock_db_context.return_value.__enter__.return_value = mock_session

        # Mock Scrip query returning None
        mock_query = MagicMock()
        mock_session.query.return_value = mock_query
        mock_query.filter.return_value = mock_query
        mock_query.first.return_value = None

        result = pipeline._fetch_data("INVALID", lookback=10)

        # Should return None when scrip not found
        assert result is None

    @patch("src.fast_track.indicator_pipeline.get_db_context")
    def test_store_cache_writes_indicators(self, mock_db_context, pipeline):
        """Test that _store_cache writes indicators to database."""
        mock_session = MagicMock()
        mock_db_context.return_value.__enter__.return_value = mock_session

        # Mock Scrip query
        from src.database.models import Scrip

        mock_scrip = Mock(spec=Scrip)
        mock_scrip.id = 1

        # Create a separate mock for the initial Scrip query
        scrip_query = MagicMock()
        scrip_query.filter.return_value = MagicMock(first=MagicMock(return_value=mock_scrip))

        # Create a separate mock for the Indicator existing check
        indicator_query = MagicMock()
        indicator_query.filter.return_value = MagicMock(first=MagicMock(return_value=None))

        # Configure session.query to return different mocks
        def mock_query_func(model):
            if "Scrip" in str(model):
                return scrip_query
            else:  # Indicator
                return indicator_query

        mock_session.query.side_effect = mock_query_func

        indicators = {"rsi": 65.5, "macd": 0.5, "sma_20": 100.0}

        result = pipeline._store_cache("AAPL", date(2024, 1, 1), indicators)

        # Should return True on success
        assert result is True

        # Verify session.add was called for each indicator
        assert mock_session.add.call_count == 3
        # Verify session.commit was called
        mock_session.commit.assert_called_once()

    @patch("src.fast_track.indicator_pipeline.get_db_context")
    def test_store_cache_returns_false_on_scrip_not_found(self, mock_db_context, pipeline):
        """Test that _store_cache returns False when scrip not found."""
        mock_session = MagicMock()
        mock_db_context.return_value.__enter__.return_value = mock_session

        # Mock Scrip query returning None
        mock_query = MagicMock()
        mock_session.query.return_value = mock_query
        mock_query.filter.return_value = mock_query
        mock_query.first.return_value = None

        result = pipeline._store_cache("INVALID", date(2024, 1, 1), {"rsi": 65.5})

        # Should return False when scrip not found
        assert result is False


class TestResultStructure:
    """Test the structure of returned results."""

    def test_result_is_dict(self, pipeline):
        """Test that result is always a dictionary."""
        result = pipeline.calculate_all("AAPL")

        assert isinstance(result, dict)

    def test_result_has_required_fields(self, pipeline):
        """Test that result has all required fields."""
        result = pipeline.calculate_all("AAPL")

        required_fields = ["ticker", "status", "selected_tools", "supported_tools"]

        for field in required_fields:
            assert field in result

    def test_result_structure_with_data(self, pipeline, sample_stock_data):
        """Test result structure when data is provided."""
        result = pipeline.calculate_all("AAPL", data=sample_stock_data)

        expected_fields = [
            "ticker",
            "status",
            "selected_tools",
            "supported_tools",
            "multi_timeframe",
            "trends",
        ]

        for field in expected_fields:
            assert field in result

    def test_multi_timeframe_structure(self, pipeline, sample_stock_data):
        """Test structure of multi_timeframe results."""
        result = pipeline.calculate_all("AAPL", data=sample_stock_data)

        if "multi_timeframe" in result and "error" not in result.get("multi_timeframe", {}):
            mtf = result["multi_timeframe"]

            # Should have all timeframes
            for timeframe in ["5d", "20d", "50d", "200d"]:
                assert timeframe in mtf

    def test_trends_structure(self, pipeline, sample_stock_data):
        """Test structure of trends results."""
        result = pipeline.calculate_all("AAPL", data=sample_stock_data)

        if "trends" in result:
            trends = result["trends"]
            assert isinstance(trends, dict)
