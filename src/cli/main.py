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


# Score interpretation helpers for decision analysis display
def _interpret_momentum_score(score: float) -> str:
    """Interpret momentum score."""
    if score >= 0.5:
        return "(strong bullish)"
    elif score >= 0.2:
        return "(bullish)"
    elif score <= -0.5:
        return "(strong bearish)"
    elif score <= -0.2:
        return "(bearish)"
    else:
        return "(neutral)"


def _interpret_trend_score(score: float) -> str:
    """Interpret trend score."""
    if score >= 0.5:
        return "(strong uptrend)"
    elif score >= 0.2:
        return "(uptrend)"
    elif score <= -0.5:
        return "(strong downtrend)"
    elif score <= -0.2:
        return "(downtrend)"
    else:
        return "(sideways)"


def _interpret_volume_score(score: float) -> str:
    """Interpret volume score."""
    if score >= 0.5:
        return "(high volume)"
    elif score >= 0.2:
        return "(above avg)"
    elif score <= -0.2:
        return "(low volume)"
    else:
        return "(normal)"


def _interpret_volatility_score(score: float) -> str:
    """Interpret volatility score."""
    if score <= -0.2:
        return "(high risk)"
    elif score >= 0.2:
        return "(low risk)"
    else:
        return "(normal)"


def _interpret_sector_score(score: float) -> str:
    """Interpret sector score."""
    if score >= 0.3:
        return "(outperforming)"
    elif score <= -0.3:
        return "(underperforming)"
    else:
        return "(in line)"


def _interpret_sr_score(score: float) -> str:
    """Interpret support/resistance score."""
    if score >= 0.4:
        return "(near support)"
    elif score <= -0.4:
        return "(near resistance)"
    else:
        return "(mid-range)"


def _interpret_timeframe_score(score: float) -> str:
    """Interpret timeframe alignment score."""
    if score >= 0.5:
        return "(aligned bullish)"
    elif score <= -0.5:
        return "(aligned bearish)"
    else:
        return "(mixed)"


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
@click.option("--force", "-f", is_flag=True, help="Force fresh calculation (bypass cache)")
def analyze(
    ticker: str, date: str | None, timeframes: str, output: str | None, verbose: bool, force: bool
):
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
        if force:
            click.echo("   Mode: Force fresh calculation")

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
            click.echo(
                f"❌ Error calculating indicators: {indicator_results.get('error')}", err=True
            )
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
        from datetime import datetime as dt

        click.echo(f"\n✓ Analysis complete for {ticker}")
        click.echo("\n" + "=" * 60)
        click.echo(f"TRADING SIGNAL ({signal.signal_date})")
        click.echo(f"Generated: {dt.now().strftime('%Y-%m-%d %H:%M:%S')}")
        click.echo("=" * 60)
        click.echo(f"Signal Type:      {signal.signal_type}")
        click.echo(f"Confidence:       {signal.confidence:.1%}")
        click.echo(f"Entry Price:      {signal.entry_price:.2f} BDT")
        click.echo(f"Target Price:     {signal.target_price:.2f} BDT")
        click.echo(f"Stop Loss:        {signal.stop_loss:.2f} BDT")
        click.echo(f"Risk/Reward:      {signal.risk_reward:.2f}")

        if signal.stop_type == "trailing":
            click.echo(f"Trailing Stop:    {signal.trailing_stop:.2f} BDT")

        click.echo(
            f"Hold Period:      {signal.recommended_hold_period[0]}-{signal.recommended_hold_period[1]} days"
        )

        # Display decision analysis (WHY the signal was generated)
        click.echo("\n" + "-" * 60)
        click.echo("DECISION ANALYSIS")
        click.echo("-" * 60)

        # Show score breakdown with threshold info
        buy_thresh = AdaptiveSignalEngine.DEFAULT_BUY_THRESHOLD
        sell_thresh = AdaptiveSignalEngine.DEFAULT_SELL_THRESHOLD
        threshold_note = f"(BUY >= {buy_thresh}, SELL <= {sell_thresh})"
        click.echo(f"Total Score:      {signal.total_score:+.3f} {threshold_note}")
        click.echo("")

        # Show individual component scores with interpretation
        score_interpretations = {
            "momentum": _interpret_momentum_score,
            "trend": _interpret_trend_score,
            "volume": _interpret_volume_score,
            "volatility": _interpret_volatility_score,
            "sector": _interpret_sector_score,
            "support_resistance": _interpret_sr_score,
            "timeframe_alignment": _interpret_timeframe_score,
        }

        for score_name, score_value in signal.scores.items():
            weight = signal.weights.get(score_name, 0.0)
            weighted = score_value * weight
            interpret_fn = score_interpretations.get(score_name)
            interpretation = interpret_fn(score_value) if interpret_fn else ""

            # Format: name (weight) score -> weighted [interpretation]
            click.echo(
                f"  {score_name:20s} {score_value:+.2f} × {weight:.2f} = {weighted:+.3f}  {interpretation}"
            )

        # Show key indicator values from decision tree
        if signal.decision_tree and "reasoning" in signal.decision_tree:
            reasoning = signal.decision_tree["reasoning"]
            click.echo("")
            click.echo("Key Indicators:")

            # RSI
            if "momentum" in reasoning and "rsi" in reasoning["momentum"]:
                rsi_info = reasoning["momentum"]["rsi"]
                rsi_val = rsi_info.get("value", 0)
                oversold = rsi_info.get("threshold_oversold", 30)
                overbought = rsi_info.get("threshold_overbought", 70)
                click.echo(
                    f"  RSI: {rsi_val:.1f} (oversold: {oversold:.0f}, overbought: {overbought:.0f})"
                )

            # MACD
            if "momentum" in reasoning and "macd" in reasoning["momentum"]:
                macd_hist = reasoning["momentum"]["macd"].get("histogram", 0)
                macd_dir = "bullish" if macd_hist > 0 else "bearish" if macd_hist < 0 else "neutral"
                click.echo(f"  MACD Histogram: {macd_hist:.2f} ({macd_dir})")

            # Support/Resistance
            if "support_resistance" in reasoning:
                sr_info = reasoning["support_resistance"]
                supports = sr_info.get("support_levels", [])
                resistances = sr_info.get("resistance_levels", [])
                if supports:
                    click.echo(f"  Support Levels: {', '.join(f'{s:.2f}' for s in supports[:3])}")
                if resistances:
                    click.echo(
                        f"  Resistance Levels: {', '.join(f'{r:.2f}' for r in resistances[:3])}"
                    )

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
                click.echo(
                    f"⚠️  Warning: Unknown output format for '{output}'. Supported: .json, .csv"
                )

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
@click.option(
    "--type",
    "signal_type",
    type=click.Choice(["BUY", "SELL", "HOLD", "all"]),
    default="all",
    help="Filter by signal type",
)
@click.option("--ticker", type=str, help="Filter by ticker symbol")
@click.option("--date", type=str, help="Filter by signal date (YYYY-MM-DD)")
@click.option("--date-from", type=str, help="Start date (YYYY-MM-DD)")
@click.option("--date-to", type=str, help="End date (YYYY-MM-DD)")
@click.option(
    "--min-confidence", type=float, default=0.0, help="Minimum confidence threshold (0.0-1.0)"
)
@click.option(
    "--max-confidence", type=float, default=1.0, help="Maximum confidence threshold (0.0-1.0)"
)
@click.option("--has-outcome", is_flag=True, help="Only signals with outcomes")
@click.option(
    "--sort-by",
    type=click.Choice(["date", "confidence", "ticker"]),
    default="date",
    help="Sort results by field",
)
@click.option("--limit", type=int, default=20, help="Limit number of results (default: 20)")
@click.option(
    "--format",
    "output_format",
    type=click.Choice(["table", "json", "csv", "compact"]),
    default="table",
    help="Output format",
)
@click.option("--output", type=click.Path(), help="Save to file (JSON or CSV)")
def signals(
    signal_type: str,
    ticker: str | None,
    date: str | None,
    date_from: str | None,
    date_to: str | None,
    min_confidence: float,
    max_confidence: float,
    has_outcome: bool,
    sort_by: str,
    limit: int,
    output_format: str,
    output: str | None,
):
    """Query existing signals from the database.

    Phase 5 CLI Enhancement - Signal query and filtering.

    Examples:
        quant-flow signals --type BUY --limit 10
        quant-flow signals --ticker GP --date-from 2025-12-01
        quant-flow signals --min-confidence 0.75 --format json
        quant-flow signals --has-outcome --sort-by confidence
    """
    from datetime import datetime

    from src.database.connection import get_db_context
    from src.database.models import SignalHistory

    click.echo("📊 Querying signals from database...")

    try:
        with get_db_context() as session:
            # Build query
            query = session.query(SignalHistory)

            # Filter by signal type
            if signal_type != "all":
                query = query.filter(SignalHistory.signal_type == signal_type)

            # Filter by ticker
            if ticker:
                query = query.filter(SignalHistory.ticker == ticker.upper())

            # Filter by specific date
            if date:
                try:
                    filter_date = datetime.strptime(date, "%Y-%m-%d").date()
                    query = query.filter(SignalHistory.signal_date == filter_date)
                except ValueError:
                    click.echo(f"❌ Error: Invalid date format '{date}'. Use YYYY-MM-DD", err=True)
                    sys.exit(1)

            # Filter by date range
            if date_from:
                try:
                    from_date = datetime.strptime(date_from, "%Y-%m-%d").date()
                    query = query.filter(SignalHistory.signal_date >= from_date)
                except ValueError:
                    click.echo(
                        f"❌ Error: Invalid date format '{date_from}'. Use YYYY-MM-DD", err=True
                    )
                    sys.exit(1)

            if date_to:
                try:
                    to_date = datetime.strptime(date_to, "%Y-%m-%d").date()
                    query = query.filter(SignalHistory.signal_date <= to_date)
                except ValueError:
                    click.echo(
                        f"❌ Error: Invalid date format '{date_to}'. Use YYYY-MM-DD", err=True
                    )
                    sys.exit(1)

            # Filter by confidence
            if min_confidence > 0:
                query = query.filter(SignalHistory.confidence >= min_confidence)
            if max_confidence < 1.0:
                query = query.filter(SignalHistory.confidence <= max_confidence)

            # Filter by outcome
            if has_outcome:
                query = query.filter(SignalHistory.outcome_result.isnot(None))

            # Sort results
            if sort_by == "date":
                query = query.order_by(SignalHistory.signal_date.desc())
            elif sort_by == "confidence":
                query = query.order_by(SignalHistory.confidence.desc())
            elif sort_by == "ticker":
                query = query.order_by(SignalHistory.ticker)

            # Apply limit
            query = query.limit(limit)

            # Execute query
            signals_list = query.all()

            if not signals_list:
                click.echo("ℹ️  No signals found matching the criteria.")
                return

            click.echo(f"✓ Found {len(signals_list)} signals\n")

            # Format output
            if output_format == "table":
                _display_signals_table(signals_list)
            elif output_format == "compact":
                _display_signals_compact(signals_list)
            elif output_format == "json":
                _display_signals_json(signals_list)
            elif output_format == "csv":
                _display_signals_csv(signals_list)

            # Save to file if requested
            if output:
                _save_signals_to_file(signals_list, output)

    except Exception as e:
        click.echo(f"❌ Error querying signals: {str(e)}", err=True)
        sys.exit(1)


def _display_signals_table(signals_list):
    """Display signals in table format."""
    try:
        from rich.console import Console
        from rich.table import Table

        console = Console()
        table = Table(title="Signal History")

        table.add_column("Ticker", style="cyan", no_wrap=True)
        table.add_column("Date", style="green")
        table.add_column("Type", style="magenta")
        table.add_column("Confidence", justify="right")
        table.add_column("Entry", justify="right")
        table.add_column("Target", justify="right")
        table.add_column("Stop", justify="right")
        table.add_column("Outcome", style="yellow")

        for sig in signals_list:
            outcome = sig.outcome_result or "-"
            confidence_pct = f"{sig.confidence:.1%}" if sig.confidence else "-"
            entry = f"{sig.entry_price:.2f}" if sig.entry_price else "-"
            target = f"{sig.target_price:.2f}" if sig.target_price else "-"
            stop = f"{sig.stop_loss:.2f}" if sig.stop_loss else "-"

            table.add_row(
                sig.ticker,
                str(sig.signal_date),
                sig.signal_type,
                confidence_pct,
                entry,
                target,
                stop,
                outcome,
            )

        console.print(table)
    except ImportError:
        # Fallback to simple table if rich not installed
        click.echo("-" * 80)
        click.echo(
            f"{'Ticker':<10} {'Date':<12} {'Type':<6} {'Conf':<8} {'Entry':<10} {'Target':<10} {'Outcome':<8}"
        )
        click.echo("-" * 80)
        for sig in signals_list:
            outcome = sig.outcome_result or "-"
            conf = f"{sig.confidence:.1%}" if sig.confidence else "-"
            entry = f"{sig.entry_price:.2f}" if sig.entry_price else "-"
            target = f"{sig.target_price:.2f}" if sig.target_price else "-"
            click.echo(
                f"{sig.ticker:<10} {str(sig.signal_date):<12} {sig.signal_type:<6} {conf:<8} {entry:<10} {target:<10} {outcome:<8}"
            )
        click.echo("-" * 80)


def _display_signals_compact(signals_list):
    """Display signals in compact format."""
    for sig in signals_list:
        outcome = f" → {sig.outcome_result}" if sig.outcome_result else ""
        conf = f"{sig.confidence:.0%}" if sig.confidence else "?"
        click.echo(f"{sig.ticker} {sig.signal_date} {sig.signal_type} ({conf}){outcome}")


def _display_signals_json(signals_list):
    """Display signals in JSON format."""
    import json

    data = []
    for sig in signals_list:
        data.append(
            {
                "ticker": sig.ticker,
                "signal_date": str(sig.signal_date),
                "signal_type": sig.signal_type,
                "confidence": sig.confidence,
                "entry_price": sig.entry_price,
                "target_price": sig.target_price,
                "stop_loss": sig.stop_loss,
                "outcome_result": sig.outcome_result,
                "return_pct": sig.return_pct,
            }
        )
    click.echo(json.dumps(data, indent=2))


def _display_signals_csv(signals_list):
    """Display signals in CSV format."""
    import csv
    import io

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        ["Ticker", "Date", "Type", "Confidence", "Entry", "Target", "Stop", "Outcome", "Return%"]
    )

    for sig in signals_list:
        writer.writerow(
            [
                sig.ticker,
                sig.signal_date,
                sig.signal_type,
                sig.confidence,
                sig.entry_price,
                sig.target_price,
                sig.stop_loss,
                sig.outcome_result,
                sig.return_pct,
            ]
        )

    click.echo(output.getvalue())


def _save_signals_to_file(signals_list, output: str):
    """Save signals to file."""
    import json

    data = []
    for sig in signals_list:
        data.append(
            {
                "ticker": sig.ticker,
                "signal_date": str(sig.signal_date),
                "signal_type": sig.signal_type,
                "confidence": sig.confidence,
                "entry_price": sig.entry_price,
                "target_price": sig.target_price,
                "stop_loss": sig.stop_loss,
                "outcome_result": sig.outcome_result,
                "return_pct": sig.return_pct,
            }
        )

    if output.endswith(".json"):
        with open(output, "w") as f:
            json.dump(data, f, indent=2)
        click.echo(f"\n💾 Saved to {output}")
    elif output.endswith(".csv"):
        import csv

        with open(output, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=data[0].keys() if data else [])
            writer.writeheader()
            writer.writerows(data)
        click.echo(f"\n💾 Saved to {output}")
    else:
        click.echo(f"⚠️  Warning: Unknown format for '{output}'. Supported: .json, .csv")


@app.command()
@click.option(
    "--type",
    "signal_type",
    type=click.Choice(["BUY", "SELL", "all"]),
    default="BUY",
    help="Signal type to scan for (default: BUY)",
)
@click.option(
    "--buy-threshold",
    type=float,
    default=None,
    help="Score threshold for BUY signals (default: 0.4)",
)
@click.option(
    "--sell-threshold",
    type=float,
    default=None,
    help="Score threshold for SELL signals (default: -0.4)",
)
@click.option("--limit", type=int, default=20, help="Maximum results to display (default: 20)")
@click.option("--min-score", type=float, help="Minimum absolute score to display")
@click.option("--verbose", "-v", is_flag=True, help="Verbose output with score details")
@click.option("--output", type=click.Path(), help="Save results to file (JSON or CSV)")
def scan(
    signal_type: str,
    buy_threshold: float | None,
    sell_threshold: float | None,
    limit: int,
    min_score: float | None,
    verbose: bool,
    output: str | None,
):
    """Scan all stocks for BUY/SELL signals.

    Scans all active stocks in the database and returns those matching
    the specified signal type. Thresholds are configurable.

    Examples:
        quant-flow scan                           # Find BUY signals (threshold: 0.4)
        quant-flow scan --type SELL               # Find SELL signals
        quant-flow scan --buy-threshold 0.3       # Lower threshold = more signals
        quant-flow scan --type all --limit 50     # Show top 50 by score
        quant-flow scan -v --output results.json  # Save detailed results
    """
    import json
    import logging

    from sqlalchemy import distinct
    from tqdm import tqdm

    from src.database.connection import get_db_context
    from src.database.models import WsDseDailyPrice
    from src.fast_track.signal_engine import AdaptiveSignalEngine

    # Suppress noisy logging during scan unless verbose
    if not verbose:
        logging.getLogger("src.fast_track").setLevel(logging.ERROR)
        logging.getLogger("src.profiling").setLevel(logging.ERROR)
        logging.getLogger("src.sectors").setLevel(logging.ERROR)
        logging.getLogger("src.backtesting").setLevel(logging.ERROR)

    # Set thresholds (use defaults if not specified)
    actual_buy_threshold = buy_threshold if buy_threshold is not None else 0.4
    actual_sell_threshold = sell_threshold if sell_threshold is not None else -0.4

    click.echo(f"🔍 Scanning for {signal_type} signals...")
    click.echo(f"   BUY threshold: >= {actual_buy_threshold}")
    click.echo(f"   SELL threshold: <= {actual_sell_threshold}")

    # Load all tickers from database
    try:
        with get_db_context() as session:
            result = session.query(distinct(WsDseDailyPrice.txn_scrip)).all()
            all_tickers = sorted([row[0] for row in result])
        click.echo(f"   Found {len(all_tickers)} stocks to scan\n")
    except Exception as e:
        click.echo(f"❌ Error loading tickers: {str(e)}", err=True)
        sys.exit(1)

    # Initialize engine with custom thresholds
    engine = AdaptiveSignalEngine(
        buy_threshold=actual_buy_threshold,
        sell_threshold=actual_sell_threshold,
    )

    # Scan all stocks
    results = []
    errors = 0

    pbar = tqdm(all_tickers, desc="Scanning", unit="stock")
    for ticker in pbar:
        pbar.set_postfix_str(ticker)
        try:
            signal = engine.generate_signal(ticker)
            # Filter by signal type and min_score
            type_matches = signal_type == "all" or (signal and signal.signal_type == signal_type)
            score_matches = min_score is None or (signal and abs(signal.total_score) >= min_score)

            if signal and type_matches and score_matches:
                results.append(
                    {
                        "ticker": ticker,
                        "signal_type": signal.signal_type,
                        "total_score": signal.total_score,
                        "confidence": signal.confidence,
                        "entry_price": signal.entry_price,
                        "target_price": signal.target_price,
                        "stop_loss": signal.stop_loss,
                        "scores": signal.scores,
                    }
                )
        except Exception:
            errors += 1

    pbar.close()

    # Sort results by score (descending for BUY, ascending for SELL)
    if signal_type == "BUY":
        results.sort(key=lambda x: x["total_score"], reverse=True)
    elif signal_type == "SELL":
        results.sort(key=lambda x: x["total_score"])
    else:
        results.sort(key=lambda x: abs(x["total_score"]), reverse=True)

    # Limit results
    results = results[:limit]

    # Display results
    click.echo(f"\n✓ Scan complete. Found {len(results)} {signal_type} signals\n")

    if not results:
        click.echo("ℹ️  No signals found matching criteria.")
        if signal_type == "BUY" and actual_buy_threshold == 0.4:
            click.echo("   Try lowering the threshold: --buy-threshold 0.3")
        elif signal_type == "SELL" and actual_sell_threshold == -0.4:
            click.echo("   Try raising the threshold: --sell-threshold -0.3")
        return

    # Display table
    click.echo("-" * 80)
    if verbose:
        click.echo(
            f"{'Ticker':<10} {'Type':<6} {'Score':>8} {'Conf':>6} {'Entry':>10} {'Target':>10} {'Stop':>10}"
        )
    else:
        click.echo(
            f"{'Ticker':<10} {'Type':<6} {'Score':>8} {'Confidence':>12} {'Entry Price':>12}"
        )
    click.echo("-" * 80)

    for r in results:
        if verbose:
            click.echo(
                f"{r['ticker']:<10} {r['signal_type']:<6} {r['total_score']:>+8.3f} "
                f"{r['confidence']:>5.1%} {r['entry_price']:>10.2f} "
                f"{r['target_price']:>10.2f} {r['stop_loss']:>10.2f}"
            )
        else:
            click.echo(
                f"{r['ticker']:<10} {r['signal_type']:<6} {r['total_score']:>+8.3f} "
                f"{r['confidence']:>11.1%} {r['entry_price']:>12.2f}"
            )

    click.echo("-" * 80)

    # Show score breakdown for verbose mode
    if verbose and results:
        click.echo("\nTop Result Score Breakdown:")
        top = results[0]
        click.echo(f"  {top['ticker']} (total: {top['total_score']:+.3f})")
        for score_name, score_value in top["scores"].items():
            click.echo(f"    {score_name}: {score_value:+.3f}")

    # Save to file if requested
    if output:
        if output.endswith(".json"):
            with open(output, "w") as f:
                json.dump(
                    {
                        "scan_type": signal_type,
                        "buy_threshold": actual_buy_threshold,
                        "sell_threshold": actual_sell_threshold,
                        "total_found": len(results),
                        "results": results,
                    },
                    f,
                    indent=2,
                    default=str,
                )
            click.echo(f"\n💾 Results saved to {output}")
        elif output.endswith(".csv"):
            import csv

            with open(output, "w", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(
                    ["Ticker", "Signal", "Score", "Confidence", "Entry", "Target", "Stop"]
                )
                for r in results:
                    writer.writerow(
                        [
                            r["ticker"],
                            r["signal_type"],
                            f"{r['total_score']:.3f}",
                            f"{r['confidence']:.1%}",
                            f"{r['entry_price']:.2f}",
                            f"{r['target_price']:.2f}",
                            f"{r['stop_loss']:.2f}",
                        ]
                    )
            click.echo(f"\n💾 Results saved to {output}")

    if errors > 0:
        click.echo(f"\n⚠️  {errors} stocks skipped due to errors")


@app.command()
def version():
    """Show version information."""
    click.echo("Quant-Flow v0.1.0")
    click.echo("AI-powered quantitative trading system for DSE")


if __name__ == "__main__":
    app()
