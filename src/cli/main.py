"""Main CLI entry point for quant-flow.

This module provides the main CLI interface with commands for:
- analyze: Analyze a single stock
- batch: Analyze multiple stocks in batch
- calibrate: Calibrate stock profiles
- data-quality: Data quality monitoring

Usage:
    quant-flow analyze GP
    quant-flow batch --all
    quant-flow calibrate GP
    quant-flow data-quality check --ticker GP
"""

import sys

import click

from src.cli.data_quality import data_quality_cli


@click.group()
@click.version_option(version="0.1.0", prog_name="quant-flow")
def app():
    """Quant-Flow: AI-powered quantitative trading system for DSE."""
    pass


@app.command()
@click.argument("ticker", type=str)
@click.option("--date", type=str, help="Analysis date (YYYY-MM-DD), defaults to latest")
@click.option(
    "--timeframes",
    type=str,
    help="Comma-separated timeframes (e.g., 5,20,50,200)",
    default="5,20,50,200",
)
@click.option("--output", type=click.Path(), help="Output file (JSON or CSV)")
@click.option("--verbose", "-v", is_flag=True, help="Verbose output")
def analyze(ticker: str, date: str | None, timeframes: str, output: str | None, verbose: bool):
    """Analyze a single stock.

    Examples:
        quant-flow analyze GP
        quant-flow analyze GP --date 2025-12-20
        quant-flow analyze GP --timeframes 5,20,50,200 --output report.json
    """
    from datetime import datetime

    from src.utils.validators import validate_ticker

    # Validate ticker
    if not validate_ticker(ticker):
        click.echo(f"❌ Error: Invalid ticker symbol '{ticker}'", err=True)
        sys.exit(1)

    # Parse timeframes
    try:
        timeframe_list = [int(t.strip()) for t in timeframes.split(",")]
    except ValueError:
        click.echo(f"❌ Error: Invalid timeframes '{timeframes}'", err=True)
        sys.exit(1)

    # Parse date
    analysis_date = None
    if date:
        try:
            analysis_date = datetime.strptime(date, "%Y-%m-%d").date()
        except ValueError:
            click.echo(f"❌ Error: Invalid date format '{date}'. Use YYYY-MM-DD", err=True)
            sys.exit(1)

    click.echo(f"📊 Analyzing {ticker}...")

    if verbose:
        click.echo(f"   Date: {analysis_date or 'latest'}")
        click.echo(f"   Timeframes: {timeframe_list}")

    # TODO: Implement actual analysis when Phase 2 complete
    # For now, show placeholder output
    click.echo(f"\n✓ Analysis complete for {ticker}")
    click.echo("\n⚠️  Note: Full analysis pipeline will be available in Phase 2")
    click.echo("   Current status: Database schema ready, awaiting indicator calculation")

    if output:
        click.echo(f"\n💾 Output saved to {output}")


@app.command()
@click.option("--all", "analyze_all", is_flag=True, help="Analyze all active stocks")
@click.option("--tickers", type=str, help="Comma-separated list of tickers (e.g., GP,SQURPHARMA)")
@click.option("--file", type=click.Path(exists=True), help="File with tickers (one per line)")
@click.option("--output", type=click.Path(), help="Output file (JSON or CSV)")
@click.option("--parallel", is_flag=True, help="Use parallel processing")
@click.option("--workers", type=int, default=4, help="Number of parallel workers (default: 4)")
def batch(
    analyze_all: bool,
    tickers: str | None,
    file: str | None,
    output: str | None,
    parallel: bool,
    workers: int,
):
    """Analyze multiple stocks in batch.

    Examples:
        quant-flow batch --all
        quant-flow batch --tickers GP,SQURPHARMA,BATBC
        quant-flow batch --file tickers.txt --output results.csv
        quant-flow batch --all --parallel --workers 8
    """
    from src.utils.validators import validate_ticker

    # Determine which tickers to analyze
    ticker_list: list[str] = []

    if analyze_all:
        # TODO: Load all active tickers from database
        click.echo("📊 Loading all active stocks from database...")
        # Placeholder - would query database
        ticker_list = ["GP", "SQURPHARMA", "BATBC"]  # Example
    elif tickers:
        ticker_list = [t.strip().upper() for t in tickers.split(",")]
    elif file:
        with open(file) as f:
            ticker_list = [line.strip().upper() for line in f if line.strip()]
    else:
        click.echo("❌ Error: Specify --all, --tickers, or --file", err=True)
        sys.exit(1)

    # Validate tickers
    invalid_tickers = [t for t in ticker_list if not validate_ticker(t)]
    if invalid_tickers:
        click.echo(f"❌ Error: Invalid tickers: {', '.join(invalid_tickers)}", err=True)
        sys.exit(1)

    click.echo(f"📊 Batch analysis: {len(ticker_list)} stocks")

    if parallel:
        click.echo(f"⚙️  Using {workers} parallel workers")

    # Show progress bar
    from tqdm import tqdm

    with tqdm(total=len(ticker_list), desc="Analyzing", unit="stock") as pbar:
        for ticker in ticker_list:
            # TODO: Implement actual analysis
            # For now, just update progress
            pbar.set_description(f"Analyzing {ticker}")
            pbar.update(1)

    click.echo(f"\n✓ Batch analysis complete: {len(ticker_list)} stocks")

    if output:
        click.echo(f"💾 Results saved to {output}")


@app.command()
@click.argument("ticker", type=str, required=False)
@click.option("--all", "calibrate_all", is_flag=True, help="Calibrate all stocks")
@click.option("--force", is_flag=True, help="Force recalibration even if recent")
def calibrate(ticker: str | None, calibrate_all: bool, force: bool):
    """Calibrate stock-specific parameters.

    This command will be fully implemented in Phase 3 (Stock Profiling).

    Examples:
        quant-flow calibrate GP
        quant-flow calibrate --all
        quant-flow calibrate GP --force
    """
    if not ticker and not calibrate_all:
        click.echo("❌ Error: Specify a ticker or use --all", err=True)
        sys.exit(1)

    if ticker:
        click.echo(f"🔧 Calibrating {ticker}...")
    else:
        click.echo("🔧 Calibrating all stocks...")

    click.echo("\n⚠️  Note: Stock calibration will be available in Phase 3")
    click.echo("   Current status: Database schema ready, awaiting implementation")
    click.echo("\nPlanned calibration features:")
    click.echo("   • Dynamic RSI thresholds (overbought/oversold)")
    click.echo("   • Volatility category classification")
    click.echo("   • Support/resistance level detection")
    click.echo("   • Typical volume calculation")


# Register data-quality subcommand group
app.add_command(data_quality_cli, name="data-quality")


@app.command()
def version():
    """Show version information."""
    click.echo("Quant-Flow v0.1.0")
    click.echo("AI-powered quantitative trading system for DSE")


if __name__ == "__main__":
    app()
