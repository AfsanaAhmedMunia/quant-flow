"""Risk management module.

This module provides position sizing and risk management functionality.

Phase 6 - EPIC 6.1: Position Sizing & Risk Management
"""

from src.risk.position_sizing import (
    PositionSizer,
    PositionSizeResult,
    calculate_position_for_signal,
)

__all__ = [
    "PositionSizeResult",
    "PositionSizer",
    "calculate_position_for_signal",
]
