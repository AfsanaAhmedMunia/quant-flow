"""Position sizing and risk management for trades.

This module provides the PositionSizer class that calculates optimal position
sizes based on risk tolerance and Kelly Criterion.

Phase 6 - EPIC 6.1: Position Sizing & Risk Management
"""

import logging
from dataclasses import dataclass
from typing import Any

logger = logging.getLogger(__name__)


@dataclass
class PositionSizeResult:
    """Result container for position sizing calculations."""

    ticker: str
    signal_type: str  # BUY, SELL, HOLD

    # Input parameters
    entry_price: float
    stop_loss: float
    target_price: float
    account_balance: float
    risk_per_trade: float  # As fraction (e.g., 0.02 = 2%)
    confidence: float  # Signal confidence (0.0 - 1.0)

    # Calculated values
    shares: int  # Number of shares to buy/sell
    position_value: float  # Total position value in BDT
    position_pct: float  # Position as % of account

    # Risk metrics
    risk_per_share: float  # Price difference from entry to stop
    total_risk: float  # Total risk in BDT
    potential_profit: float  # Max profit if target hit
    risk_reward_ratio: float  # Reward / Risk ratio

    # Kelly Criterion values
    kelly_fraction: float  # Optimal fraction from Kelly formula
    kelly_shares: int  # Shares based on Kelly
    kelly_capped: bool  # Whether Kelly was capped

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            "ticker": self.ticker,
            "signal_type": self.signal_type,
            "entry_price": self.entry_price,
            "stop_loss": self.stop_loss,
            "target_price": self.target_price,
            "account_balance": self.account_balance,
            "risk_per_trade": self.risk_per_trade,
            "confidence": self.confidence,
            "shares": self.shares,
            "position_value": self.position_value,
            "position_pct": self.position_pct,
            "risk_per_share": self.risk_per_share,
            "total_risk": self.total_risk,
            "potential_profit": self.potential_profit,
            "risk_reward_ratio": self.risk_reward_ratio,
            "kelly_fraction": self.kelly_fraction,
            "kelly_shares": self.kelly_shares,
            "kelly_capped": self.kelly_capped,
        }


class PositionSizer:
    """Calculate position sizes based on risk management rules.

    This class implements multiple position sizing methods:
    1. Fixed fractional risk (default 2% per trade)
    2. Kelly Criterion (optimal based on win rate and R:R ratio)
    3. Combined approach (minimum of both for conservative sizing)

    Usage:
        sizer = PositionSizer(account_balance=1000000.0)

        result = sizer.calculate_position_size(
            ticker="GP",
            signal_type="BUY",
            entry_price=450.0,
            stop_loss=437.5,
            target_price=475.0,
            confidence=0.75,
        )

        print(f"Recommended shares: {result.shares}")
        print(f"Position value: {result.position_value:.2f} BDT")
    """

    # Default risk parameters
    DEFAULT_RISK_PER_TRADE = 0.02  # 2% risk per trade
    MAX_KELLY_FRACTION = 0.25  # Cap Kelly at 25% of capital
    MIN_KELLY_FRACTION = 0.0  # No negative sizing

    # Lot size for DSE (minimum tradeable quantity)
    LOT_SIZE = 1

    def __init__(
        self,
        account_balance: float = 1000000.0,
        risk_per_trade: float = 0.02,
        use_kelly: bool = True,
        kelly_fraction_cap: float = 0.25,
    ):
        """Initialize the position sizer.

        Args:
            account_balance: Total account value in BDT (default: 1,000,000)
            risk_per_trade: Fraction of account to risk per trade (default: 0.02 = 2%)
            use_kelly: Whether to use Kelly Criterion (default: True)
            kelly_fraction_cap: Maximum fraction for Kelly (default: 0.25 = 25%)
        """
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")

        self.account_balance = account_balance
        self.risk_per_trade = risk_per_trade
        self.use_kelly = use_kelly
        self.kelly_fraction_cap = kelly_fraction_cap

        self.logger.info(
            f"PositionSizer initialized (balance={account_balance:.0f}, "
            f"risk={risk_per_trade:.1%}, kelly={use_kelly})"
        )

    def calculate_position_size(
        self,
        ticker: str,
        signal_type: str,
        entry_price: float,
        stop_loss: float,
        target_price: float,
        confidence: float,
        account_balance: float | None = None,
        risk_per_trade: float | None = None,
    ) -> PositionSizeResult:
        """Calculate position size for a trade.

        Uses combined approach:
        1. Calculate shares based on fixed risk (2% of account)
        2. Calculate shares based on Kelly Criterion
        3. Use minimum of both (conservative approach)

        Args:
            ticker: Stock ticker symbol
            signal_type: "BUY", "SELL", or "HOLD"
            entry_price: Planned entry price
            stop_loss: Stop loss price
            target_price: Target/take-profit price
            confidence: Signal confidence (0.0 - 1.0), used as win probability
            account_balance: Override account balance (optional)
            risk_per_trade: Override risk per trade (optional)

        Returns:
            PositionSizeResult with calculated position size and metrics
        """
        self.logger.info(f"[{ticker}] Calculating position size for {signal_type}")

        # Use provided values or defaults
        balance = account_balance or self.account_balance
        risk_fraction = risk_per_trade or self.risk_per_trade

        # Calculate risk per share (difference between entry and stop)
        risk_per_share = abs(entry_price - stop_loss)

        if risk_per_share <= 0:
            self.logger.warning(f"[{ticker}] Invalid risk per share: {risk_per_share}")
            risk_per_share = entry_price * 0.02  # Default to 2% of price

        # Calculate reward per share
        reward_per_share = abs(target_price - entry_price)

        # Risk/Reward ratio
        risk_reward_ratio = reward_per_share / risk_per_share if risk_per_share > 0 else 0

        # Method 1: Fixed fractional risk
        max_risk_amount = balance * risk_fraction
        shares_by_risk = int(max_risk_amount / risk_per_share)

        self.logger.debug(
            f"[{ticker}] Fixed risk: {max_risk_amount:.0f} BDT, shares: {shares_by_risk}"
        )

        # Method 2: Kelly Criterion
        kelly_fraction = self._calculate_kelly_fraction(
            confidence=confidence,
            risk_reward_ratio=risk_reward_ratio,
        )

        # Kelly position value and shares
        kelly_position_value = balance * kelly_fraction
        kelly_shares = int(kelly_position_value / entry_price)

        kelly_capped = kelly_fraction >= self.kelly_fraction_cap

        self.logger.debug(
            f"[{ticker}] Kelly: fraction={kelly_fraction:.2%}, shares: {kelly_shares}, "
            f"capped: {kelly_capped}"
        )

        # Combined approach: take minimum (conservative)
        if self.use_kelly:
            final_shares = min(shares_by_risk, kelly_shares)
        else:
            final_shares = shares_by_risk

        # Ensure at least LOT_SIZE shares
        final_shares = max(final_shares, self.LOT_SIZE)

        # Round to lot size
        final_shares = (final_shares // self.LOT_SIZE) * self.LOT_SIZE

        # Calculate final position metrics
        position_value = final_shares * entry_price
        position_pct = position_value / balance
        total_risk = final_shares * risk_per_share
        potential_profit = final_shares * reward_per_share

        result = PositionSizeResult(
            ticker=ticker,
            signal_type=signal_type,
            entry_price=entry_price,
            stop_loss=stop_loss,
            target_price=target_price,
            account_balance=balance,
            risk_per_trade=risk_fraction,
            confidence=confidence,
            shares=final_shares,
            position_value=position_value,
            position_pct=position_pct,
            risk_per_share=risk_per_share,
            total_risk=total_risk,
            potential_profit=potential_profit,
            risk_reward_ratio=risk_reward_ratio,
            kelly_fraction=kelly_fraction,
            kelly_shares=kelly_shares,
            kelly_capped=kelly_capped,
        )

        self.logger.info(
            f"[{ticker}] Position size: {final_shares} shares, "
            f"value: {position_value:.0f} BDT ({position_pct:.1%} of account), "
            f"risk: {total_risk:.0f} BDT"
        )

        return result

    def _calculate_kelly_fraction(
        self,
        confidence: float,
        risk_reward_ratio: float,
    ) -> float:
        """Calculate Kelly Criterion fraction.

        Kelly Formula:
            f = (b × p - q) / b

        Where:
            f = fraction of capital to wager
            b = odds (risk/reward ratio)
            p = probability of winning (confidence)
            q = probability of losing (1 - p)

        Args:
            confidence: Probability of winning (0.0 - 1.0)
            risk_reward_ratio: Reward / Risk ratio

        Returns:
            Kelly fraction (clamped to 0.0 - kelly_fraction_cap)
        """
        if risk_reward_ratio <= 0:
            return self.MIN_KELLY_FRACTION

        # p = win probability (confidence)
        # q = loss probability
        # b = odds (R:R ratio)
        p = confidence
        q = 1 - confidence
        b = risk_reward_ratio

        # Kelly formula: f = (b × p - q) / b
        kelly = (b * p - q) / b

        # Clamp to allowed range
        kelly = max(self.MIN_KELLY_FRACTION, min(self.kelly_fraction_cap, kelly))

        self.logger.debug(f"Kelly calculation: p={p:.2f}, q={q:.2f}, b={b:.2f}, kelly={kelly:.2%}")

        return kelly

    def calculate_risk_metrics(
        self,
        entry_price: float,
        stop_loss: float,
        target_price: float,
        shares: int,
    ) -> dict[str, float]:
        """Calculate detailed risk and profit metrics for a position.

        Args:
            entry_price: Entry price per share
            stop_loss: Stop loss price
            target_price: Target price
            shares: Number of shares

        Returns:
            Dict with risk metrics:
            {
                "risk_amount": Total risk in BDT,
                "potential_profit": Max profit if target hit,
                "risk_reward_ratio": P/L ratio,
                "position_value": Total position value,
                "breakeven_move_pct": % move needed to breakeven (with fees),
            }
        """
        risk_per_share = abs(entry_price - stop_loss)
        reward_per_share = abs(target_price - entry_price)

        risk_amount = shares * risk_per_share
        potential_profit = shares * reward_per_share
        position_value = shares * entry_price

        risk_reward_ratio = reward_per_share / risk_per_share if risk_per_share > 0 else 0

        # Estimate breakeven with typical DSE fees (0.5% round trip)
        fees_pct = 0.005
        breakeven_move_pct = fees_pct * 100  # As percentage

        return {
            "risk_amount": risk_amount,
            "potential_profit": potential_profit,
            "risk_reward_ratio": risk_reward_ratio,
            "position_value": position_value,
            "breakeven_move_pct": breakeven_move_pct,
        }

    def update_account_balance(self, new_balance: float):
        """Update the account balance.

        Args:
            new_balance: New account balance in BDT
        """
        old_balance = self.account_balance
        self.account_balance = new_balance
        self.logger.info(f"Account balance updated: {old_balance:.0f} → {new_balance:.0f} BDT")

    def set_risk_parameters(
        self,
        risk_per_trade: float | None = None,
        kelly_fraction_cap: float | None = None,
        use_kelly: bool | None = None,
    ):
        """Update risk parameters.

        Args:
            risk_per_trade: New risk per trade fraction
            kelly_fraction_cap: New Kelly fraction cap
            use_kelly: Whether to use Kelly Criterion
        """
        if risk_per_trade is not None:
            self.risk_per_trade = risk_per_trade

        if kelly_fraction_cap is not None:
            self.kelly_fraction_cap = kelly_fraction_cap

        if use_kelly is not None:
            self.use_kelly = use_kelly

        self.logger.info(
            f"Risk parameters updated: risk={self.risk_per_trade:.1%}, "
            f"kelly_cap={self.kelly_fraction_cap:.1%}, use_kelly={self.use_kelly}"
        )


def calculate_position_for_signal(
    signal: Any,
    account_balance: float = 1000000.0,
    risk_per_trade: float = 0.02,
) -> PositionSizeResult:
    """Convenience function to calculate position size for a Signal object.

    Args:
        signal: Signal object with entry_price, stop_loss, target_price, confidence
        account_balance: Account balance in BDT
        risk_per_trade: Risk per trade fraction

    Returns:
        PositionSizeResult with calculated position size
    """
    sizer = PositionSizer(
        account_balance=account_balance,
        risk_per_trade=risk_per_trade,
    )

    return sizer.calculate_position_size(
        ticker=signal.ticker,
        signal_type=signal.signal_type,
        entry_price=signal.entry_price,
        stop_loss=signal.stop_loss,
        target_price=signal.target_price,
        confidence=signal.confidence,
    )
