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

    try:
        # Import analysis components
        from src.fast_track.indicator_pipeline import IndicatorPipeline
        from src.fast_track.signal_engine import AdaptiveSignalEngine

        # Step 1: Calculate indicators
        if verbose:
            click.echo("\n📈 Step 1: Calculating indicators...")

        pipeline = IndicatorPipeline()
        indicator_results = pipeline.calculate_all(ticker=ticker, data=None, context=None)

        if indicator_results.get("status") == "error":
            click.echo(f"❌ Error calculating indicators: {indicator_results.get('error')}", err=True)
            sys.exit(1)

        if verbose:
            indicators = indicator_results.get("indicators", {})
            click.echo(f"   ✓ Calculated {len(indicators)} indicators")

        # Step 2: Generate trading signal
        if verbose:
            click.echo("\n🎯 Step 2: Generating trading signal...")

        engine = AdaptiveSignalEngine()
        signal = engine.generate_signal(ticker=ticker, target_date=analysis_date)

        if not signal:
            click.echo(f"❌ Error: Could not generate signal for {ticker}", err=True)
            sys.exit(1)

        # Step 3: Display results
        click.echo(f"\n✓ Analysis complete for {ticker}")
        click.echo("\n" + "=" * 60)
        click.echo("TRADING SIGNAL")
        click.echo("=" * 60)
        click.echo(f"Signal Type:      {signal.signal_type}")
        click.echo(f"Confidence:       {signal.confidence:.1%}")
        click.echo(f"Entry Price:      {signal.entry_price:.2f} BDT")
        click.echo(f"Target Price:     {signal.target_price:.2f} BDT")
        click.echo(f"Stop Loss:        {signal.stop_loss:.2f} BDT")
        click.echo(f"Risk/Reward:      {signal.risk_reward:.2f}")

        if signal.stop_type == "trailing":
            click.echo(f"Trailing Stop:    {signal.trailing_stop:.2f} BDT")

        click.echo(f"Hold Period:      {signal.recommended_hold_period[0]}-{signal.recommended_hold_period[1]} days")

        # Display warnings if any
        if signal.warnings:
            click.echo("\n⚠️  Warnings:")
            for warning in signal.warnings:
                click.echo(f"   • {warning}")

        # Display key indicators if verbose
        if verbose:
            click.echo("\n" + "=" * 60)
            click.echo("KEY INDICATORS")
            click.echo("=" * 60)
            indicators = indicator_results.get("indicators", {})

            # Show most relevant indicators
            key_indicators = {
                "RSI_14": "RSI (14)",
                "SMA_20": "SMA (20)",
                "SMA_50": "SMA (50)",
                "MACD_line_12_26_9": "MACD Line",
                "MACD_signal_12_26_9": "MACD Signal",
                "BB_upper_20_2": "Bollinger Upper",
                "BB_lower_20_2": "Bollinger Lower",
                "ATR_14": "ATR (14)",
            }

            for key, label in key_indicators.items():
                value = indicators.get(key)
                if value is not None:
                    click.echo(f"{label:20s} {value:.2f}")

            # Show scores breakdown
            click.echo("\n" + "=" * 60)
            click.echo("SCORE BREAKDOWN")
            click.echo("=" * 60)
            for score_name, score_value in signal.scores.items():
                weight = signal.weights.get(score_name, 0.0)
                click.echo(f"{score_name:25s} {score_value:6.2f} (weight: {weight:.2f})")
            click.echo(f"{'TOTAL SCORE':25s} {signal.total_score:6.2f}")

        # Save to output file if requested
        if output:
            import json
            from datetime import datetime

            output_data = {
                "ticker": ticker,
                "analysis_date": (analysis_date or date.today()).isoformat(),
                "signal": {
                    "signal_id": signal.signal_id,
                    "signal_type": signal.signal_type,
                    "confidence": signal.confidence,
                    "entry_price": signal.entry_price,
                    "target_price": signal.target_price,
                    "stop_loss": signal.stop_loss,
                    "trailing_stop": signal.trailing_stop,
                    "risk_reward": signal.risk_reward,
                    "hold_period": {
                        "min_days": signal.recommended_hold_period[0],
                        "max_days": signal.recommended_hold_period[1],
                    },
                    "stop_type": signal.stop_type,
                    "exit_conditions": signal.exit_conditions,
                    "warnings": signal.warnings,
                },
                "indicators": indicator_results.get("indicators", {}),
                "scores": signal.scores,
                "weights": signal.weights,
                "total_score": signal.total_score,
                "decision_tree": signal.decision_tree,
                "generated_at": datetime.now().isoformat(),
            }

            if output.endswith(".json"):
                with open(output, "w") as f:
                    json.dump(output_data, f, indent=2, default=str)
                click.echo(f"\n💾 Analysis saved to {output}")
            elif output.endswith(".csv"):
                import csv

                with open(output, "w", newline="") as f:
                    writer = csv.writer(f)
                    writer.writerow(["Metric", "Value"])
                    writer.writerow(["Ticker", ticker])
                    writer.writerow(["Signal Type", signal.signal_type])
                    writer.writerow(["Confidence", f"{signal.confidence:.1%}"])
                    writer.writerow(["Entry Price", f"{signal.entry_price:.2f}"])
                    writer.writerow(["Target Price", f"{signal.target_price:.2f}"])
                    writer.writerow(["Stop Loss", f"{signal.stop_loss:.2f}"])
                    writer.writerow(["Risk/Reward", f"{signal.risk_reward:.2f}"])
                click.echo(f"\n💾 Analysis saved to {output}")
            else:
                click.echo(f"⚠️  Warning: Unknown output format for '{output}'. Supported: .json, .csv")

    except Exception as e:
        click.echo(f"\n❌ Error during analysis: {str(e)}", err=True)
        if verbose:
            import traceback

            traceback.print_exc()
        sys.exit(1)


@app.command()
@click.option("--all", "analyze_all", is_flag=True, help="Analyze all active stocks")
@click.option("--tickers", type=str, help="Comma-separated list of tickers (e.g., GP,SQURPHARMA)")
@click.option("--file", type=click.Path(exists=True), help="File with tickers (one per line)")
@click.option("--output", type=click.Path(), help="Output file (JSON or CSV)")
@click.option("--parallel", is_flag=True, help="Use parallel processing (thread-based)")
@click.option("--workers", type=int, default=4, help="Number of parallel workers (default: 4)")
@click.option("--verbose", "-v", is_flag=True, help="Verbose output")
def batch(
    analyze_all: bool,
    tickers: str | None,
    file: str | None,
    output: str | None,
    parallel: bool,
    workers: int,
    verbose: bool,
):
    """Analyze multiple stocks in batch.

    Examples:
        quant-flow batch --all
        quant-flow batch --tickers GP,SQURPHARMA,BATBC
        quant-flow batch --file tickers.txt --output results.csv
        quant-flow batch --all --parallel --workers 8
    """
    import json

    from tqdm import tqdm

    from src.fast_track.batch_calculator import BatchCalculator
    from src.utils.validators import validate_ticker

    # Determine which tickers to analyze
    ticker_list: list[str] = []

    if analyze_all:
        click.echo("📊 Loading all active stocks from GIBD database...")
        # Load distinct tickers from ws_dse_daily_prices
        from sqlalchemy import distinct

        from src.database.connection import get_db_context
        from src.database.models import WsDseDailyPrice

        try:
            with get_db_context() as session:
                result = session.query(distinct(WsDseDailyPrice.txn_scrip)).all()
                ticker_list = sorted([row[0] for row in result])
            click.echo(f"   Found {len(ticker_list)} active stocks in GIBD")
        except Exception as e:
            click.echo(f"❌ Error loading tickers from database: {str(e)}", err=True)
            sys.exit(1)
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

    # Initialize batch calculator
    execution_mode = "thread" if parallel else "sequential"
    if verbose:
        click.echo(f"⚙️  Execution mode: {execution_mode} ({workers} workers)")

    batch_calc = BatchCalculator(execution_mode=execution_mode, max_workers=workers)

    # Progress tracking
    pbar = tqdm(total=len(ticker_list), desc="Analyzing", unit="stock")

    def progress_callback(current: int, total: int):
        """Update progress bar."""
        pbar.update(current - pbar.n)

    try:
        # Run batch calculation
        results = batch_calc.calculate_batch(
            ticker_list,
            context=None,  # Could add market context here
            progress_callback=progress_callback,
        )

        pbar.close()

        # Summary output
        summary = results.get_summary()
        click.echo("\n✓ Batch analysis complete")
        click.echo(f"  ✓ Successful: {summary['successful']}/{summary['total']}")
        click.echo(f"  ✗ Failed: {summary['failed']}/{summary['total']}")
        click.echo(f"  📊 Success rate: {summary['success_rate']:.1f}%")

        # Show detailed results if requested
        if verbose and results.results:
            click.echo(f"\n📈 Detailed Results ({len(results.results)} successful):")
            for ticker, result in sorted(results.results.items())[:10]:
                indicators_count = len(result.get("indicators", {}))
                click.echo(f"  {ticker:8s} - {indicators_count:3d} indicators calculated")

        # Show errors if any
        if results.errors and verbose:
            click.echo(f"\n❌ Errors ({len(results.errors)} failed):")
            for ticker, error in sorted(results.errors.items())[:10]:
                click.echo(f"  {ticker:8s} - {error}")

        # Save results to output file if specified
        if output:
            # Determine output format from extension
            if output.endswith(".json"):
                output_data = {
                    "summary": summary,
                    "successful": len(results.results),
                    "failed": len(results.errors),
                    "results": results.results if verbose else {},
                    "errors": results.errors if verbose else {},
                }
                with open(output, "w") as f:
                    json.dump(output_data, f, indent=2, default=str)
                click.echo(f"\n💾 JSON results saved to {output}")

            elif output.endswith(".csv"):
                import csv

                with open(output, "w", newline="") as f:
                    writer = csv.writer(f)
                    writer.writerow(["Ticker", "Status", "Indicators", "Error"])
                    for ticker, result in results.results.items():
                        indicators_count = len(result.get("indicators", {}))
                        writer.writerow([ticker, "success", indicators_count, ""])
                    for ticker, error in results.errors.items():
                        writer.writerow([ticker, "error", 0, error])
                click.echo(f"\n💾 CSV results saved to {output}")

    except Exception as e:
        pbar.close()
        click.echo(f"\n❌ Error during batch analysis: {e}", err=True)
        if verbose:
            import traceback

            traceback.print_exc()
        sys.exit(1)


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
