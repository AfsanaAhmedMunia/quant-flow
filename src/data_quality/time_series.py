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

    def check_ohlcv_consistency(self, df: pd.DataFrame) -> tuple[float, list[str]]:
        """Check OHLCV data consistency rules.

        Validates:
        - High >= Low
        - Close within [Low, High]
        - Open within [Low, High]
        - Volume outliers (>10x average)
        - Price spike detection (>20% change)

        Args:
            df: DataFrame with OHLCV columns

        Returns:
            Tuple of (consistency_score, list_of_issues)
            - score: 0.0 to 1.0 (percentage of rows passing all checks)
            - issues: detailed descriptions of consistency violations
        """
        if df.empty:
            return 1.0, []  # No data = no inconsistencies

        required = ["open", "high", "low", "close", "volume"]
        missing = [f for f in required if f not in df.columns]
        if missing:
            return 0.0, [f"Missing required columns: {', '.join(missing)}"]

        issues = []
        total_rows = len(df)

        # Check High >= Low
        high_low_valid = df["high"] >= df["low"]
        high_low_failures = (~high_low_valid).sum()
        if high_low_failures > 0:
            issues.append(
                f"High < Low in {high_low_failures} rows ({high_low_failures/total_rows*100:.1f}%)"
            )

        # Check Close within [Low, High]
        close_valid = (df["close"] >= df["low"]) & (df["close"] <= df["high"])
        close_failures = (~close_valid).sum()
        if close_failures > 0:
            issues.append(
                f"Close outside [Low,High] in {close_failures} rows ({close_failures/total_rows*100:.1f}%)"
            )

        # Check Open within [Low, High]
        open_valid = (df["open"] >= df["low"]) & (df["open"] <= df["high"])
        open_failures = (~open_valid).sum()
        if open_failures > 0:
            issues.append(
                f"Open outside [Low,High] in {open_failures} rows ({open_failures/total_rows*100:.1f}%)"
            )

        # Check volume outliers (>10x average)
        if "volume" in df.columns:
            avg_volume = df["volume"].mean()
            if avg_volume > 0:
                volume_outliers = (df["volume"] > 10 * avg_volume).sum()
                if volume_outliers > 0:
                    issues.append(
                        f"Volume outliers (>10x avg) in {volume_outliers} rows ({volume_outliers/total_rows*100:.1f}%)"
                    )

        # Check price spike detection (>20% change from previous close)
        if len(df) > 1:
            df_sorted = df.sort_values("date") if "date" in df.columns else df
            price_changes = df_sorted["close"].pct_change().abs()
            price_spikes = (price_changes > 0.20).sum()
            if price_spikes > 0:
                issues.append(
                    f"Price spikes (>20% change) in {price_spikes} rows ({price_spikes/total_rows*100:.1f}%)"
                )

        # Count rows passing ALL checks
        all_valid = high_low_valid & close_valid & open_valid
        passed_rows = all_valid.sum()

        consistency_score = passed_rows / total_rows if total_rows > 0 else 1.0

        return consistency_score, issues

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

        # Check consistency (OHLCV rules)
        consistency, consistency_issues = self.check_ohlcv_consistency(df)
        issues.extend(consistency_issues)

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
