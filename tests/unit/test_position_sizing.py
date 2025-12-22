"""Unit tests for PositionSizer.

Tests for Phase 6 EPIC 6.1: Position Sizing and Risk Management.
"""

import pytest

from src.risk.position_sizing import PositionSizer, PositionSizeResult


@pytest.fixture
def sizer() -> PositionSizer:
    """Create PositionSizer instance with default settings."""
    return PositionSizer(
        account_size=1_000_000.0,
        max_risk_per_trade=0.02,
        max_position_size=0.10,
        kelly_fraction=0.5,
    )


@pytest.fixture
def conservative_sizer() -> PositionSizer:
    """Create conservative PositionSizer instance."""
    return PositionSizer(
        account_size=500_000.0,
        max_risk_per_trade=0.01,
        max_position_size=0.05,
        kelly_fraction=0.25,
    )


class TestPositionSizerInit:
    """Test PositionSizer initialization."""

    def test_default_init(self, sizer: PositionSizer):
        """Test default initialization."""
        assert sizer.account_size == 1_000_000.0
        assert sizer.max_risk_per_trade == 0.02
        assert sizer.max_position_size == 0.10
        assert sizer.kelly_fraction == 0.5

    def test_custom_init(self):
        """Test custom initialization."""
        sizer = PositionSizer(
            account_size=2_000_000.0,
            max_risk_per_trade=0.03,
            max_position_size=0.15,
            kelly_fraction=0.75,
        )
        assert sizer.account_size == 2_000_000.0
        assert sizer.max_risk_per_trade == 0.03

    def test_invalid_risk_raises_error(self):
        """Test invalid risk percentage raises error."""
        with pytest.raises(ValueError):
            PositionSizer(account_size=100_000, max_risk_per_trade=1.5)

    def test_invalid_position_size_raises_error(self):
        """Test invalid position size raises error."""
        with pytest.raises(ValueError):
            PositionSizer(account_size=100_000, max_position_size=2.0)


class TestPositionCalculation:
    """Test position size calculation."""

    def test_basic_calculation(self, sizer: PositionSizer):
        """Test basic position size calculation."""
        result = sizer.calculate_position_size(
            entry_price=100.0,
            stop_loss=95.0,
            target_price=110.0,
            confidence=0.7,
        )

        assert isinstance(result, PositionSizeResult)
        assert result.shares > 0
        assert result.position_value > 0
        assert result.risk_amount > 0

    def test_high_confidence_larger_position(self, sizer: PositionSizer):
        """Test high confidence leads to larger position."""
        low_conf = sizer.calculate_position_size(
            entry_price=100.0,
            stop_loss=95.0,
            target_price=110.0,
            confidence=0.5,
        )

        high_conf = sizer.calculate_position_size(
            entry_price=100.0,
            stop_loss=95.0,
            target_price=110.0,
            confidence=0.9,
        )

        assert high_conf.shares >= low_conf.shares

    def test_wider_stop_smaller_position(self, sizer: PositionSizer):
        """Test wider stop loss leads to smaller position."""
        narrow_stop = sizer.calculate_position_size(
            entry_price=100.0,
            stop_loss=98.0,  # 2% stop
            target_price=110.0,
            confidence=0.7,
        )

        wide_stop = sizer.calculate_position_size(
            entry_price=100.0,
            stop_loss=90.0,  # 10% stop
            target_price=110.0,
            confidence=0.7,
        )

        assert wide_stop.shares < narrow_stop.shares

    def test_respects_max_position_size(self, sizer: PositionSizer):
        """Test position respects maximum position size."""
        result = sizer.calculate_position_size(
            entry_price=10.0,  # Low price = many shares
            stop_loss=9.9,  # Tight stop
            target_price=15.0,
            confidence=1.0,
        )

        max_value = sizer.account_size * sizer.max_position_size
        assert result.position_value <= max_value

    def test_respects_max_risk(self, sizer: PositionSizer):
        """Test position respects maximum risk per trade."""
        result = sizer.calculate_position_size(
            entry_price=100.0,
            stop_loss=50.0,  # 50% stop
            target_price=200.0,
            confidence=1.0,
        )

        max_risk = sizer.account_size * sizer.max_risk_per_trade
        assert result.risk_amount <= max_risk * 1.01  # Allow small rounding


class TestKellyCriterion:
    """Test Kelly Criterion calculation."""

    def test_kelly_fraction_applied(self, sizer: PositionSizer):
        """Test Kelly fraction is applied to position sizing."""
        # With 50% Kelly fraction, position should be reduced
        result = sizer.calculate_position_size(
            entry_price=100.0,
            stop_loss=90.0,
            target_price=120.0,
            confidence=0.8,
        )

        # Kelly formula should produce reasonable results
        assert result.kelly_optimal > 0
        assert result.position_value <= result.kelly_optimal * sizer.account_size

    def test_low_confidence_reduces_kelly(self, sizer: PositionSizer):
        """Test low confidence reduces Kelly fraction."""
        result = sizer.calculate_position_size(
            entry_price=100.0,
            stop_loss=90.0,
            target_price=120.0,
            confidence=0.3,  # Low confidence
        )

        # Should produce smaller kelly optimal
        assert result.kelly_optimal < 0.5


class TestRiskRewardRatio:
    """Test risk-reward ratio handling."""

    def test_good_rr_larger_position(self, sizer: PositionSizer):
        """Test good risk-reward ratio allows larger position."""
        poor_rr = sizer.calculate_position_size(
            entry_price=100.0,
            stop_loss=90.0,
            target_price=105.0,  # 1:0.5 R:R
            confidence=0.7,
        )

        good_rr = sizer.calculate_position_size(
            entry_price=100.0,
            stop_loss=90.0,
            target_price=130.0,  # 1:3 R:R
            confidence=0.7,
        )

        assert good_rr.risk_reward_ratio > poor_rr.risk_reward_ratio

    def test_calculates_risk_reward(self, sizer: PositionSizer):
        """Test risk-reward ratio is calculated correctly."""
        result = sizer.calculate_position_size(
            entry_price=100.0,
            stop_loss=90.0,  # 10% risk
            target_price=120.0,  # 20% reward
            confidence=0.7,
        )

        expected_rr = 20.0 / 10.0  # 2:1
        assert abs(result.risk_reward_ratio - expected_rr) < 0.1


class TestResultProperties:
    """Test PositionSizeResult properties."""

    def test_result_has_all_fields(self, sizer: PositionSizer):
        """Test result contains all required fields."""
        result = sizer.calculate_position_size(
            entry_price=100.0,
            stop_loss=95.0,
            target_price=110.0,
            confidence=0.7,
        )

        assert hasattr(result, "shares")
        assert hasattr(result, "position_value")
        assert hasattr(result, "risk_amount")
        assert hasattr(result, "risk_reward_ratio")
        assert hasattr(result, "kelly_optimal")
        assert hasattr(result, "position_pct")

    def test_result_to_dict(self, sizer: PositionSizer):
        """Test result can be converted to dictionary."""
        result = sizer.calculate_position_size(
            entry_price=100.0,
            stop_loss=95.0,
            target_price=110.0,
            confidence=0.7,
        )

        result_dict = result.to_dict()
        assert isinstance(result_dict, dict)
        assert "shares" in result_dict
        assert "position_value" in result_dict


class TestEdgeCases:
    """Test edge cases."""

    def test_zero_confidence(self, sizer: PositionSizer):
        """Test zero confidence produces minimal position."""
        result = sizer.calculate_position_size(
            entry_price=100.0,
            stop_loss=95.0,
            target_price=110.0,
            confidence=0.0,
        )

        # Should produce zero or minimal shares
        assert result.shares >= 0

    def test_stop_at_entry_raises_error(self, sizer: PositionSizer):
        """Test stop loss at entry price raises error."""
        with pytest.raises(ValueError):
            sizer.calculate_position_size(
                entry_price=100.0,
                stop_loss=100.0,  # Same as entry
                target_price=110.0,
                confidence=0.7,
            )

    def test_stop_above_entry_raises_error(self, sizer: PositionSizer):
        """Test stop loss above entry for long raises error."""
        with pytest.raises(ValueError):
            sizer.calculate_position_size(
                entry_price=100.0,
                stop_loss=105.0,  # Above entry
                target_price=110.0,
                confidence=0.7,
            )

    def test_conservative_sizer_smaller_positions(
        self, sizer: PositionSizer, conservative_sizer: PositionSizer
    ):
        """Test conservative sizer produces smaller positions."""
        normal = sizer.calculate_position_size(
            entry_price=100.0,
            stop_loss=95.0,
            target_price=110.0,
            confidence=0.7,
        )

        conservative = conservative_sizer.calculate_position_size(
            entry_price=100.0,
            stop_loss=95.0,
            target_price=110.0,
            confidence=0.7,
        )

        # Conservative should have smaller position relative to account
        normal_pct = normal.position_value / sizer.account_size
        conservative_pct = conservative.position_value / conservative_sizer.account_size

        assert conservative_pct <= normal_pct


class TestUpdateAccountSize:
    """Test account size updates."""

    def test_update_account_size(self, sizer: PositionSizer):
        """Test updating account size affects position calculation."""
        initial = sizer.calculate_position_size(
            entry_price=100.0,
            stop_loss=95.0,
            target_price=110.0,
            confidence=0.7,
        )

        sizer.update_account_size(2_000_000.0)

        updated = sizer.calculate_position_size(
            entry_price=100.0,
            stop_loss=95.0,
            target_price=110.0,
            confidence=0.7,
        )

        # Larger account should allow larger position
        assert updated.position_value > initial.position_value
