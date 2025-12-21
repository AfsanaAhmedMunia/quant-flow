"""Time series data quality checks for stock market data.

This module extends the base DataQualityChecker with domain-specific
checks for OHLCV (Open, High, Low, Close, Volume) stock data.
"""

from datetime import datetime, timedelta
from typing import Any

import pandas as pd

from src.data_quality.checker import DataQualityChecker, DataQualityResult


class TimeSeriesQualityChecker(DataQualityChecker):
    """Quality checker for time series stock data.

    Extends base checker with time-series specific validations:
    - Missing dates detection
    - OHLCV completeness
    - Price/volume validation
    """

    def __init__(self, **kwargs: Any):
        """Initialize time series checker.

        Args:
            **kwargs: Arguments passed to DataQualityChecker
        """
        # Default required fields for OHLCV data
        if "required_fields" not in kwargs:
            kwargs["required_fields"] = ["date", "open", "high", "low", "close", "volume"]
        super().__init__(**kwargs)

    def check_time_series_completeness(self, df: pd.DataFrame, frequency: str = "D") -> float:
        """Check for missing dates in time series.

        Args:
            df: DataFrame with 'date' column
            frequency: Expected frequency ('D' for daily, 'H' for hourly, etc.)

        Returns:
            Completeness score (0.0 to 1.0)
            - 1.0: no missing dates
            - 0.0: more than 10% dates missing
        """
        if df.empty or "date" not in df.columns:
            return 0.0

        # Convert to datetime if needed
        dates = pd.to_datetime(df["date"])
        dates = dates.sort_values()

        # Generate expected date range
        start_date = dates.min()
        end_date = dates.max()
        expected_dates = pd.date_range(start=start_date, end=end_date, freq=frequency)

        # Count present vs expected (excluding weekends for daily stock data)
        if frequency == "D":
            # Filter out weekends from expected dates
            expected_dates = expected_dates[expected_dates.dayofweek < 5]

        present_count = len(dates)
        expected_count = len(expected_dates)

        if expected_count == 0:
            return 1.0

        completeness = present_count / expected_count

        # Score: 100% = 1.0, drops to 0.0 at 90% completeness
        if completeness >= 1.0:
            return 1.0
        elif completeness < 0.9:
            return 0.0
        else:
            # Linear scale from 0.9 (score 0.0) to 1.0 (score 1.0)
            return (completeness - 0.9) / 0.1

    def check_field_completeness(self, df: pd.DataFrame) -> dict[str, float]:
        """Check completeness of each required field.

        Args:
            df: DataFrame with required fields

        Returns:
            Dictionary mapping field name to completeness score
        """
        results = {}
        total_rows = len(df)

        if total_rows == 0:
            return {field: 0.0 for field in self.required_fields}

        for field in self.required_fields:
            if field not in df.columns:
                results[field] = 0.0
                continue

            # Count non-null, non-zero values (zero is suspicious for prices)
            if field in ["open", "high", "low", "close"]:
                valid_count = ((df[field].notna()) & (df[field] > 0)).sum()
            elif field == "volume":
                # Volume can be zero (though suspicious)
                valid_count = df[field].notna().sum()
            else:
                valid_count = df[field].notna().sum()

            results[field] = valid_count / total_rows

        return results

    def check_ohlcv_dataframe(
        self,
        df: pd.DataFrame,
        frequency: str = "D",
        max_age: timedelta | None = None,
    ) -> DataQualityResult:
        """Comprehensive quality check for OHLCV DataFrame.

        Args:
            df: DataFrame with OHLCV data and 'date' column
            frequency: Expected data frequency
            max_age: Maximum acceptable data age

        Returns:
            DataQualityResult with detailed quality assessment
        """
        issues: list[str] = []

        # Check time series completeness (missing dates)
        time_completeness = self.check_time_series_completeness(df, frequency)
        if time_completeness < 1.0:
            if df.empty or "date" not in df.columns:
                issues.append("No date data available")
            else:
                dates = pd.to_datetime(df["date"]).sort_values()
                start = dates.min().strftime("%Y-%m-%d")
                end = dates.max().strftime("%Y-%m-%d")
                missing_pct = (1 - time_completeness) * 100
                issues.append(
                    f"Missing {missing_pct:.1f}% of expected dates in range {start} to {end}"
                )

        # Check field completeness (nulls, zeros)
        field_scores = self.check_field_completeness(df)
        field_completeness = sum(field_scores.values()) / len(field_scores) if field_scores else 0.0

        for field, score in field_scores.items():
            if score < 1.0:
                missing_pct = (1 - score) * 100
                if field in ["open", "high", "low", "close"]:
                    issues.append(f"{field.title()}: {missing_pct:.1f}% null or zero (invalid)")
                else:
                    issues.append(f"{field.title()}: {missing_pct:.1f}% null values")

        # Combine time and field completeness
        completeness = (time_completeness + field_completeness) / 2

        # Check freshness
        if not df.empty and "date" in df.columns:
            latest_date = pd.to_datetime(df["date"]).max()
            # Convert pandas Timestamp to datetime
            latest_datetime = latest_date.to_pydatetime()
            freshness = self.check_freshness(latest_datetime, max_age)

            if freshness < 1.0:
                age_days = (datetime.now() - latest_datetime).days
                issues.append(
                    f"Data is {age_days} days old (last: {latest_datetime.strftime('%Y-%m-%d')})"
                )
        else:
            freshness = 0.0
            issues.append("No date data for freshness check")

        # For now, consistency is 1.0 (will implement in P1.2.1c)
        consistency = 1.0

        # Calculate overall score
        score = self.calculate_score(completeness, consistency, freshness)

        return DataQualityResult(
            score=score,
            completeness=completeness,
            consistency=consistency,
            freshness=freshness,
            issues=issues,
            timestamp=datetime.now(),
        )
