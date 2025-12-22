"""Fast Track indicator calculators.

This package contains calculator classes for various technical indicators
and multi-timeframe analysis.
"""

from .multi_timeframe import InsufficientDataError, MultiTimeframeCalculator

__all__ = ["MultiTimeframeCalculator", "InsufficientDataError"]
