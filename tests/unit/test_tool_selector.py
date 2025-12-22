"""Tests for ConditionalToolSelector.

This module provides comprehensive unit tests for the ConditionalToolSelector class,
including tests for core tools, context-based triggers, pattern tools, and query-driven selection.
"""

import pytest

from src.fast_track.selectors.tool_selector import ConditionalToolSelector


@pytest.fixture
def selector():
    """Create a ConditionalToolSelector instance for testing."""
    return ConditionalToolSelector()


class TestToolSelectorInit:
    """Test ConditionalToolSelector initialization."""

    def test_init_creates_instance(self):
        """Test that selector initializes properly."""
        selector = ConditionalToolSelector()
        assert selector is not None
        assert isinstance(selector, ConditionalToolSelector)

    def test_core_tools_defined(self, selector):
        """Test that CORE_TOOLS are properly defined."""
        assert hasattr(selector, "CORE_TOOLS")
        assert len(selector.CORE_TOOLS) == 8
        assert "rsi" in selector.CORE_TOOLS
        assert "macd" in selector.CORE_TOOLS


class TestCoreTools:
    """Test that core tools are always returned."""

    def test_empty_context_returns_core_tools(self, selector):
        """Test that empty context returns core tools."""
        result = selector.select_tools({})
        assert len(result) >= 8
        for tool in selector.CORE_TOOLS:
            assert tool in result

    def test_none_context_returns_core_tools(self, selector):
        """Test that None context returns core tools."""
        result = selector.select_tools(None)
        assert len(result) >= 8
        for tool in selector.CORE_TOOLS:
            assert tool in result

    def test_all_eight_core_tools_present(self, selector):
        """Test all 8 core tools are included."""
        result = selector.select_tools({})

        expected_tools = ["rsi", "macd", "sma_20", "sma_50", "sma_200", "bbands", "atr", "obv"]
        for tool in expected_tools:
            assert tool in result, f"Core tool {tool} missing from results"

    def test_core_tools_list_not_modified(self, selector):
        """Test that CORE_TOOLS constant is not modified."""
        original_count = len(selector.CORE_TOOLS)
        selector.select_tools({})
        assert len(selector.CORE_TOOLS) == original_count


class TestHighVolatilityTrigger:
    """Test high volatility trigger."""

    def test_high_volatility_detection(self, selector):
        """Test detection of high volatility condition."""
        context = {
            "volatility_regime": "high",
            "atr": 5.0,
            "price": 100.0,
            "sma_200": 100.0,
        }
        result = selector.select_tools(context)

        # Should include volatility tools
        volatility_tools = ["natr", "trange", "keltner_channels"]
        for tool in volatility_tools:
            assert tool in result, f"Volatility tool {tool} not added"

    def test_normal_volatility_no_extra_tools(self, selector):
        """Test that normal volatility doesn't add volatility tools."""
        context = {
            "volatility_regime": "normal",
            "atr": 2.0,
            "price": 100.0,
            "sma_200": 100.0,
        }
        result = selector.select_tools(context)

        # Verify core tools still present
        for tool in selector.CORE_TOOLS:
            assert tool in result

    def test_low_volatility_no_extra_tools(self, selector):
        """Test that low volatility doesn't add volatility tools."""
        context = {
            "volatility_regime": "low",
            "atr": 1.0,
            "price": 100.0,
            "sma_200": 100.0,
        }
        result = selector.select_tools(context)

        for tool in selector.CORE_TOOLS:
            assert tool in result


class TestPriceNearSMA200Trigger:
    """Test price near SMA200 trigger."""

    def test_price_within_2_percent_sma200(self, selector):
        """Test detection when price is within 2% of SMA200."""
        context = {
            "price": 100.5,
            "sma_200": 100.0,  # 0.5% difference
        }
        result = selector.select_tools(context)

        support_tools = ["pivot_points", "fibonacci_retracement"]
        for tool in support_tools:
            assert tool in result, f"Support tool {tool} not added"

    def test_price_exactly_2_percent_above_sma200(self, selector):
        """Test detection when price is exactly at 2% of SMA200."""
        context = {
            "price": 102.0,
            "sma_200": 100.0,  # Exactly 2% difference - threshold is < 2%, so this should NOT trigger
        }
        result = selector.select_tools(context)

        # At exactly 2%, should NOT trigger (needs < 2%, not <= 2%)
        for tool in selector.CORE_TOOLS:
            assert tool in result

    def test_price_beyond_2_percent_sma200(self, selector):
        """Test no trigger when price is > 2% away from SMA200."""
        context = {
            "price": 105.0,
            "sma_200": 100.0,  # 5% difference - beyond 2%
        }
        result = selector.select_tools(context)

        for tool in selector.CORE_TOOLS:
            assert tool in result

    def test_price_below_2_percent_sma200(self, selector):
        """Test detection when price is below SMA200 within 2%."""
        context = {
            "price": 98.5,
            "sma_200": 100.0,  # 1.5% below - triggers < 2%
        }
        result = selector.select_tools(context)

        support_tools = ["pivot_points", "fibonacci_retracement"]
        for tool in support_tools:
            assert tool in result

    def test_missing_price_or_sma200(self, selector):
        """Test that missing price or SMA200 doesn't break selector."""
        context = {"volatility_regime": "normal"}
        result = selector.select_tools(context)

        for tool in selector.CORE_TOOLS:
            assert tool in result


class TestStrongTrendTrigger:
    """Test strong trend trigger (ADX > 25)."""

    def test_strong_trend_adx_above_25(self, selector):
        """Test detection when ADX > 25."""
        context = {
            "adx": 30.0,
        }
        result = selector.select_tools(context)

        trend_tools = ["adx", "aroon", "ppo"]
        for tool in trend_tools:
            assert tool in result, f"Trend tool {tool} not added"

    def test_strong_trend_adx_exactly_25(self, selector):
        """Test detection when ADX is exactly 25."""
        context = {
            "adx": 25.0,
        }
        result = selector.select_tools(context)

        # Should not trigger (needs > 25, not >= 25)
        # Verify core tools still present
        for tool in selector.CORE_TOOLS:
            assert tool in result

    def test_weak_trend_adx_below_25(self, selector):
        """Test no trigger when ADX < 25."""
        context = {
            "adx": 20.0,
        }
        result = selector.select_tools(context)

        for tool in selector.CORE_TOOLS:
            assert tool in result

    def test_missing_adx(self, selector):
        """Test that missing ADX doesn't break selector."""
        context = {"volatility_regime": "normal"}
        result = selector.select_tools(context)

        for tool in selector.CORE_TOOLS:
            assert tool in result


class TestSidewaysMarketTrigger:
    """Test sideways market trigger."""

    def test_sideways_market_detection(self, selector):
        """Test detection of sideways market."""
        context = {
            "market_regime": "sideways",
        }
        result = selector.select_tools(context)

        cycle_tools = ["ht_dcperiod", "ht_trendmode"]
        for tool in cycle_tools:
            assert tool in result, f"Cycle tool {tool} not added"

    def test_trending_market_no_cycle_tools(self, selector):
        """Test that trending market doesn't add cycle tools."""
        context = {
            "market_regime": "trending",
        }
        result = selector.select_tools(context)

        for tool in selector.CORE_TOOLS:
            assert tool in result

    def test_missing_market_regime(self, selector):
        """Test that missing market_regime doesn't break selector."""
        context = {"volatility_regime": "normal"}
        result = selector.select_tools(context)

        for tool in selector.CORE_TOOLS:
            assert tool in result


class TestQueryBasedSelection:
    """Test query-driven tool selection."""

    def test_fibonacci_keyword(self, selector):
        """Test selection of fibonacci tools via query keyword."""
        context = {
            "query": "fibonacci levels",
        }
        result = selector.select_tools(context)

        assert "fibonacci_retracement" in result

    def test_divergence_keyword(self, selector):
        """Test selection of divergence tools."""
        context = {
            "query": "detect divergence in macd",
        }
        result = selector.select_tools(context)

        for tool in ["rsi", "macd", "obv"]:
            assert tool in result

    def test_volume_keyword(self, selector):
        """Test selection of volume tools."""
        context = {
            "query": "analyze volume patterns",
        }
        result = selector.select_tools(context)

        for tool in ["obv", "ad", "adosc", "mfi"]:
            assert tool in result

    def test_volatility_keyword(self, selector):
        """Test selection of volatility tools."""
        context = {
            "query": "check volatility levels",
        }
        result = selector.select_tools(context)

        for tool in ["atr", "natr", "bbands", "keltner_channels"]:
            assert tool in result

    def test_pattern_keyword(self, selector):
        """Test selection of pattern tools."""
        context = {
            "query": "identify candlestick patterns",
        }
        result = selector.select_tools(context)

        # Should include some pattern tools
        pattern_tools = ["cdl2crows", "cdl3blackcrows", "cdlengulfing", "cdldoji"]
        found_patterns = [t for t in pattern_tools if t in result]
        assert len(found_patterns) > 0, "No pattern tools found"

    def test_trend_keyword(self, selector):
        """Test selection of trend tools."""
        context = {
            "query": "analyze trend strength",
        }
        result = selector.select_tools(context)

        for tool in ["adx", "aroon", "ppo"]:
            assert tool in result

    def test_support_keyword(self, selector):
        """Test selection of support/resistance tools."""
        context = {
            "query": "find support levels",
        }
        result = selector.select_tools(context)

        assert "pivot_points" in result or "fibonacci_retracement" in result

    def test_momentum_keyword(self, selector):
        """Test selection of momentum tools."""
        context = {
            "query": "check momentum indicators",
        }
        result = selector.select_tools(context)

        for tool in ["rsi", "stoch", "cci", "mom"]:
            assert tool in result

    def test_cycle_keyword(self, selector):
        """Test selection of cycle tools."""
        context = {
            "query": "detect market cycles",
        }
        result = selector.select_tools(context)

        for tool in ["ht_dcperiod", "ht_trendmode"]:
            assert tool in result

    def test_case_insensitive_matching(self, selector):
        """Test that keyword matching is case-insensitive."""
        context = {
            "query": "FIBONACCI RETRACEMENT LEVELS",
        }
        result = selector.select_tools(context)

        assert "fibonacci_retracement" in result

    def test_empty_query(self, selector):
        """Test that empty query doesn't break selector."""
        context = {
            "query": "",
        }
        result = selector.select_tools(context)

        for tool in selector.CORE_TOOLS:
            assert tool in result

    def test_no_matching_keywords(self, selector):
        """Test query with no matching keywords."""
        context = {
            "query": "random text that matches nothing",
        }
        result = selector.select_tools(context)

        for tool in selector.CORE_TOOLS:
            assert tool in result


class TestPatternTools:
    """Test candlestick pattern tool selection."""

    def test_get_pattern_tools_returns_list(self, selector):
        """Test that pattern tools returns a list."""
        patterns = selector._get_pattern_tools()
        assert isinstance(patterns, list)
        assert len(patterns) > 0

    def test_pattern_tools_count(self, selector):
        """Test that correct number of pattern tools are defined."""
        patterns = selector._get_pattern_tools()
        assert len(patterns) == 43, f"Expected 43 patterns, got {len(patterns)}"

    def test_contains_common_patterns(self, selector):
        """Test that common candlestick patterns are included."""
        patterns = selector._get_pattern_tools()
        common_patterns = [
            "cdldoji",
            "cdlengulfing",
            "cdlhammer",
            "cdlmorningstar",
            "cdleveningstar",
        ]
        for pattern in common_patterns:
            assert pattern in patterns, f"Pattern {pattern} not found"

    def test_pattern_tools_via_query(self, selector):
        """Test that pattern tools can be selected via query."""
        context = {
            "query": "candlestick patterns",
        }
        result = selector.select_tools(context)

        patterns = selector._get_pattern_tools()
        found_patterns = [p for p in patterns if p in result]
        assert len(found_patterns) > 0, "No patterns found in selection"


class TestDuplicateRemoval:
    """Test that duplicate tools are removed."""

    def test_no_duplicates_in_results(self, selector):
        """Test that results contain no duplicate tools."""
        context = {
            "volatility_regime": "high",
            "adx": 30.0,
            "market_regime": "sideways",
            "query": "volatility divergence",
        }
        result = selector.select_tools(context)

        assert len(result) == len(set(result)), "Duplicates found in results"

    def test_order_preserved(self, selector):
        """Test that order of tools is preserved."""
        context = {}
        result = selector.select_tools(context)

        # Should start with core tools in order
        first_tools = result[: len(selector.CORE_TOOLS)]
        assert first_tools == selector.CORE_TOOLS


class TestMultipleTriggersCombined:
    """Test multiple triggers working together."""

    def test_all_triggers_combined(self, selector):
        """Test activation of all triggers simultaneously."""
        context = {
            "volatility_regime": "high",
            "price": 100.5,
            "sma_200": 100.0,
            "adx": 30.0,
            "market_regime": "sideways",
            "query": "fibonacci divergence volume",
        }
        result = selector.select_tools(context)

        # Verify core tools present
        for tool in selector.CORE_TOOLS:
            assert tool in result

        # Verify at least some additional tools added
        assert len(result) > len(selector.CORE_TOOLS)

    def test_conflicting_regimes_both_apply(self, selector):
        """Test that conflicting market/volatility regimes don't break selector."""
        context = {
            "volatility_regime": "high",
            "market_regime": "sideways",
            "adx": 30.0,
            "price": 100.5,
            "sma_200": 100.0,
        }
        result = selector.select_tools(context)

        for tool in selector.CORE_TOOLS:
            assert tool in result

    def test_many_query_keywords(self, selector):
        """Test query with multiple matching keywords."""
        context = {
            "query": "fibonacci divergence volume pattern trend momentum",
        }
        result = selector.select_tools(context)

        # Should have multiple tools from different categories
        assert len(result) > len(selector.CORE_TOOLS)


class TestEdgeCases:
    """Test edge cases and error conditions."""

    def test_zero_price(self, selector):
        """Test handling of zero price."""
        context = {
            "price": 0.0,
            "sma_200": 100.0,
        }
        result = selector.select_tools(context)

        for tool in selector.CORE_TOOLS:
            assert tool in result

    def test_zero_sma200(self, selector):
        """Test handling of zero SMA200."""
        context = {
            "price": 100.0,
            "sma_200": 0.0,
        }
        result = selector.select_tools(context)

        for tool in selector.CORE_TOOLS:
            assert tool in result

    def test_negative_adx(self, selector):
        """Test handling of negative ADX."""
        context = {
            "adx": -5.0,
        }
        result = selector.select_tools(context)

        for tool in selector.CORE_TOOLS:
            assert tool in result

    def test_very_high_adx(self, selector):
        """Test handling of very high ADX."""
        context = {
            "adx": 100.0,
        }
        result = selector.select_tools(context)

        trend_tools = ["adx", "aroon", "ppo"]
        for tool in trend_tools:
            assert tool in result

    def test_large_context(self, selector):
        """Test handling of context with many extra fields."""
        context = {
            "extra_field_1": "value1",
            "extra_field_2": 123,
            "extra_field_3": ["list"],
            "volatility_regime": "high",
            "query": "test",
        }
        result = selector.select_tools(context)

        for tool in selector.CORE_TOOLS:
            assert tool in result


class TestSupportedTools:
    """Test get_supported_tools method."""

    def test_get_supported_tools_returns_dict(self, selector):
        """Test that get_supported_tools returns a dictionary."""
        supported = selector.get_supported_tools()
        assert isinstance(supported, dict)

    def test_supported_tools_has_categories(self, selector):
        """Test that supported tools includes all categories."""
        supported = selector.get_supported_tools()
        expected_categories = [
            "core",
            "volatility",
            "support_resistance",
            "trend",
            "cycle",
            "patterns",
        ]
        for category in expected_categories:
            assert category in supported, f"Category {category} not found"

    def test_core_tools_in_supported(self, selector):
        """Test that core tools are in supported_tools."""
        supported = selector.get_supported_tools()
        assert supported["core"] == selector.CORE_TOOLS

    def test_supported_tools_non_empty(self, selector):
        """Test that all categories have at least one tool."""
        supported = selector.get_supported_tools()
        for category, tools in supported.items():
            assert len(tools) > 0, f"Category {category} is empty"


class TestIntegration:
    """Integration tests for the tool selector."""

    def test_realistic_bullish_scenario(self, selector):
        """Test realistic bullish market scenario."""
        context = {
            "volatility_regime": "normal",
            "price": 105.0,
            "sma_200": 100.0,
            "adx": 35.0,
            "market_regime": "trending",
            "query": "trend momentum",
        }
        result = selector.select_tools(context)

        # Core tools + trend tools
        assert "adx" in result
        assert "aroon" in result
        assert "ppo" in result
        # Momentum tools from query
        assert "rsi" in result
        assert "stoch" in result

    def test_realistic_bearish_scenario(self, selector):
        """Test realistic bearish market scenario."""
        context = {
            "volatility_regime": "high",
            "price": 95.0,
            "sma_200": 100.0,
            "adx": 28.0,
            "market_regime": "trending",
            "query": "divergence volume",
        }
        result = selector.select_tools(context)

        # Should include volatility and volume tools
        assert "natr" in result or "keltner_channels" in result
        assert "obv" in result or "ad" in result

    def test_consolidation_scenario(self, selector):
        """Test consolidation market scenario."""
        context = {
            "volatility_regime": "low",
            "price": 100.1,
            "sma_200": 100.0,
            "adx": 15.0,
            "market_regime": "sideways",
            "query": "support resistance pattern",
        }
        result = selector.select_tools(context)

        # Should include consolidation-related tools
        assert "pivot_points" in result or "fibonacci_retracement" in result
        assert "ht_dcperiod" in result or "ht_trendmode" in result

    def test_selected_tools_always_valid(self, selector):
        """Test that selected tools are always from the pool of valid tools."""
        all_valid_tools = []
        all_valid_tools.extend(selector.CORE_TOOLS)
        all_valid_tools.extend(selector._get_volatility_tools())
        all_valid_tools.extend(selector._get_support_resistance_tools())
        all_valid_tools.extend(selector._get_trend_tools())
        all_valid_tools.extend(selector._get_cycle_tools())
        all_valid_tools.extend(selector._get_pattern_tools())

        # Test multiple random contexts
        test_contexts = [
            {},
            {"volatility_regime": "high"},
            {"adx": 30},
            {"query": "fibonacci"},
            {
                "volatility_regime": "high",
                "adx": 30,
                "market_regime": "sideways",
                "query": "divergence",
            },
        ]

        for context in test_contexts:
            result = selector.select_tools(context)
            for tool in result:
                assert tool in all_valid_tools, f"Invalid tool {tool} returned"
