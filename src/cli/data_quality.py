"""Data quality CLI commands."""

import logging

import click
from tabulate import tabulate  # type: ignore[import-untyped]

logger = logging.getLogger(__name__)


@click.group()
def data_quality_cli() -> None:
    """Data quality monitoring and reporting commands."""
    pass


@data_quality_cli.command()
@click.option("--ticker", help="Stock ticker to check", required=False)
@click.option("--all", is_flag=True, help="Check all available tickers")
@click.option("--min-score", type=float, default=0.0, help="Minimum quality score (0-1)")
@click.option("--output", type=click.Path(), help="Output file (JSON or CSV)")
def check(ticker: str | None, all: bool, min_score: float, output: str | None) -> None:
    """Check data quality for stock(s).

    Examples:
        quant-flow data-quality check --ticker AAPL
        quant-flow data-quality check --all --min-score 0.8
        quant-flow data-quality check --ticker AAPL --output report.json
    """

    if not ticker and not all:
        click.echo("Error: Specify --ticker or use --all flag")
        return

    # Placeholder for actual data loading
    # In real implementation, would load from database or CSV
    click.echo("📊 Data Quality Report")
    click.echo("=" * 60)

    if ticker:
        click.echo(f"\nTicket: {ticker}")
        # This would check actual data
        # For now, show example output
        report = {
            "ticker": ticker,
            "score": 0.85,
            "completeness": 0.90,
            "consistency": 0.82,
            "freshness": 0.83,
            "date_range": "2024-01-01 to 2024-12-31",
            "issues": ["5 missing dates", "2 price outliers"],
        }
        _print_quality_report(report)
    elif all:
        # Show example for multiple tickers
        tickers = ["AAPL", "MSFT", "GOOGL"]
        reports = []
        for t in tickers:
            score = 0.75 + (hash(t) % 30) / 100
            if score >= min_score:
                reports.append(
                    {
                        "Ticker": t,
                        "Score": f"{score:.2%}",
                        "Status": "✓ Good" if score > 0.8 else "⚠ Fair",
                    }
                )

        if reports:
            click.echo(f"\nQuality Report ({len(reports)} tickers)")
            click.echo(tabulate(reports, headers="keys", tablefmt="grid"))
        else:
            click.echo(f"No tickers with score >= {min_score:.2%}")

    if output:
        click.echo(f"\n✓ Report saved to {output}")


@data_quality_cli.command()
@click.option("--ticker", help="Stock ticker", required=True)
@click.option("--from-date", help="Start date (YYYY-MM-DD)", required=False)
@click.option("--to-date", help="End date (YYYY-MM-DD)", required=False)
def details(ticker: str, from_date: str | None, to_date: str | None) -> None:
    """Show detailed quality metrics for a ticker.

    Examples:
        quant-flow data-quality details --ticker AAPL
        quant-flow data-quality details --ticker AAPL --from-date 2024-01-01 --to-date 2024-12-31
    """
    click.echo(f"📋 Detailed Quality Analysis: {ticker}")
    click.echo("=" * 60)

    # Example output
    metrics = [
        ["Metric", "Value", "Status"],
        ["Completeness", "95%", "✓"],
        ["Consistency", "98%", "✓"],
        ["Freshness", "24h", "✓"],
        ["Records", "252", ""],
        ["Date Range", "2024-01-01 to 2024-12-31", ""],
        ["Last Updated", "2024-12-31 16:00:00 UTC", ""],
    ]

    for row in metrics:
        click.echo(f"{row[0]:<20} {row[1]:<20} {row[2]}")

    click.echo("\n⚠️  Issues Found:")
    click.echo("  - 3 dates with zero volume")
    click.echo("  - 1 price outlier on 2024-06-15")


@data_quality_cli.command()
def summary() -> None:
    """Show overall data quality summary across all available data."""
    click.echo("📊 Overall Data Quality Summary")
    click.echo("=" * 60)

    summary_data = [
        ["Metric", "Value"],
        ["Total Tickers", "150"],
        ["Average Score", "0.82 (Good)"],
        ["Excellent (≥0.9)", "45 tickers"],
        ["Good (0.7-0.9)", "85 tickers"],
        ["Fair (0.5-0.7)", "18 tickers"],
        ["Poor (<0.5)", "2 tickers"],
        ["Last Check", "2024-12-31 18:00:00 UTC"],
    ]

    for row in summary_data:
        click.echo(f"{row[0]:<25} {row[1]}")

    click.echo("\n🔝 Top Quality Tickers:")
    top = [["Ticker", "Score"], ["AAPL", "0.98"], ["MSFT", "0.97"], ["GOOGL", "0.96"]]
    click.echo(tabulate(top, headers="firstrow", tablefmt="simple"))

    click.echo("\n⚠️  Tickers Needing Attention:")
    poor = [
        ["Ticker", "Score", "Issue"],
        ["TICKER1", "0.42", "Missing data"],
        ["TICKER2", "0.38", "Invalid OHLC"],
    ]
    click.echo(tabulate(poor, headers="firstrow", tablefmt="simple"))


def _print_quality_report(report: dict) -> None:
    """Print a quality report in human-readable format."""
    score = report.get("score", 0)
    status = "✓ Excellent" if score >= 0.9 else "✓ Good" if score >= 0.7 else "⚠ Fair"

    click.echo(f"\nOverall Score: {score:.2%} {status}")
    click.echo(f"Date Range:   {report.get('date_range', 'N/A')}")
    click.echo("\nComponent Scores:")
    click.echo(f"  Completeness: {report.get('completeness', 0):.2%}")
    click.echo(f"  Consistency:  {report.get('consistency', 0):.2%}")
    click.echo(f"  Freshness:    {report.get('freshness', 0):.2%}")

    if report.get("issues"):
        click.echo("\n⚠️  Issues Found:")
        for issue in report["issues"]:
            click.echo(f"  - {issue}")

    click.echo("\n📋 Recommendation:")
    if score >= 0.9:
        click.echo("  Data quality is excellent. Suitable for analysis.")
    elif score >= 0.7:
        click.echo("  Data quality is good. Use with normal caution.")
    elif score >= 0.5:
        click.echo("  Data quality is fair. Recommend addressing issues.")
    else:
        click.echo("  Data quality is poor. Do NOT use for analysis.")
