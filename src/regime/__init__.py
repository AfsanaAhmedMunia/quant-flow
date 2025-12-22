"""Market Regime Detection module.

This module provides market regime detection and classification functionality
for adaptive signal thresholds.

Phase 5 Optimization - EPIC 5.2: Market Regime Detection
"""

from src.regime.detector import (
    MarketRegimeDetector,
    RegimeResult,
    RegimeType,
    TrendDirection,
    VolatilityLevel,
)

__all__ = [
    "MarketRegimeDetector",
    "RegimeResult",
    "RegimeType",
    "TrendDirection",
    "VolatilityLevel",
]
