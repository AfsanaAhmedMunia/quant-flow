"""Integration tests for CLI commands.

Tests all CLI commands end-to-end:
- analyze command (valid/invalid ticker)
- batch command (small set)
- calibrate command
- data-quality commands
- Error scenarios
- Output format validation
"""

import os
import tempfile

import pytest
from click.testing import CliRunner

from src.cli.main import app


@pytest.fixture
def cli_runner():
    """Create Click CLI test runner."""
    return CliRunner()


@pytest.fixture
def temp_output_file():
    """Create temporary output file."""
    with tempfile.NamedTemporaryFile(mode="w", delete=False, suffix=".json") as f:
        temp_path = f.name
    yield temp_path
    # Cleanup
    if os.path.exists(temp_path):
        os.remove(temp_path)


@pytest.fixture
def temp_ticker_file():
    """Create temporary ticker file."""
    with tempfile.NamedTemporaryFile(mode="w", delete=False, suffix=".txt") as f:
        f.write("GP\n")
        f.write("SQURPHARMA\n")
        f.write("BATBC\n")
        temp_path = f.name
    yield temp_path
    # Cleanup
    if os.path.exists(temp_path):
        os.remove(temp_path)


class TestAnalyzeCommand:
    """Test 'analyze' command."""

    def test_analyze_valid_ticker(self, cli_runner):
        """Test analyzing a valid ticker."""
        result = cli_runner.invoke(app, ["analyze", "GP"])

        assert result.exit_code == 0
        assert "Analyzing GP" in result.output
        assert "Analysis complete" in result.output

    def test_analyze_invalid_ticker(self, cli_runner):
        """Test analyzing invalid ticker shows error."""
        # Very long ticker (invalid)
        result = cli_runner.invoke(app, ["analyze", "VERYLONGINVALIDTICKER12345"])

        assert result.exit_code == 1
        assert "Invalid ticker symbol" in result.output

    def test_analyze_with_date(self, cli_runner):
        """Test analyze with specific date."""
        result = cli_runner.invoke(app, ["analyze", "GP", "--date", "2025-12-20"])

        assert result.exit_code == 0
        assert "Analyzing GP" in result.output

    def test_analyze_invalid_date_format(self, cli_runner):
        """Test invalid date format shows error."""
        result = cli_runner.invoke(app, ["analyze", "GP", "--date", "2025/12/20"])

        assert result.exit_code == 1
        assert "Invalid date format" in result.output

    def test_analyze_with_custom_timeframes(self, cli_runner):
        """Test analyze with custom timeframes."""
        result = cli_runner.invoke(app, ["analyze", "GP", "--timeframes", "10,30,60"])

        assert result.exit_code == 0

    def test_analyze_invalid_timeframes(self, cli_runner):
        """Test invalid timeframes show error."""
        result = cli_runner.invoke(app, ["analyze", "GP", "--timeframes", "abc,def"])

        assert result.exit_code == 1
        assert "Invalid timeframes" in result.output

    def test_analyze_with_output_file(self, cli_runner, temp_output_file):
        """Test analyze with output file."""
        result = cli_runner.invoke(app, ["analyze", "GP", "--output", temp_output_file])

        assert result.exit_code == 0
        assert "Output saved" in result.output

    def test_analyze_verbose_mode(self, cli_runner):
        """Test analyze with verbose flag."""
        result = cli_runner.invoke(app, ["analyze", "GP", "--verbose"])

        assert result.exit_code == 0
        assert "Date:" in result.output
        assert "Timeframes:" in result.output


class TestBatchCommand:
    """Test 'batch' command."""

    def test_batch_with_tickers(self, cli_runner):
        """Test batch analysis with ticker list."""
        result = cli_runner.invoke(app, ["batch", "--tickers", "GP,SQURPHARMA,BATBC"])

        assert result.exit_code == 0
        assert "Batch analysis: 3 stocks" in result.output
        assert "Batch analysis complete" in result.output

    def test_batch_with_file(self, cli_runner, temp_ticker_file):
        """Test batch analysis with ticker file."""
        result = cli_runner.invoke(app, ["batch", "--file", temp_ticker_file])

        assert result.exit_code == 0
        assert "Batch analysis: 3 stocks" in result.output

    def test_batch_with_all_flag(self, cli_runner):
        """Test batch analysis of all stocks."""
        result = cli_runner.invoke(app, ["batch", "--all"])

        assert result.exit_code == 0
        assert "Batch analysis" in result.output

    def test_batch_no_input_error(self, cli_runner):
        """Test batch without input shows error."""
        result = cli_runner.invoke(app, ["batch"])

        assert result.exit_code == 1
        assert "Specify --all, --tickers, or --file" in result.output

    def test_batch_invalid_ticker(self, cli_runner):
        """Test batch with invalid ticker shows error."""
        result = cli_runner.invoke(app, ["batch", "--tickers", "GP,INVALIDTICKER123456789012345"])

        assert result.exit_code == 1
        assert "Invalid tickers" in result.output

    def test_batch_with_parallel(self, cli_runner):
        """Test batch with parallel processing."""
        result = cli_runner.invoke(
            app, ["batch", "--tickers", "GP,SQURPHARMA", "--parallel", "--workers", "2"]
        )

        assert result.exit_code == 0
        assert "parallel workers" in result.output

    def test_batch_with_output(self, cli_runner, temp_output_file):
        """Test batch with output file."""
        result = cli_runner.invoke(app, ["batch", "--tickers", "GP", "--output", temp_output_file])

        assert result.exit_code == 0
        assert "Results saved" in result.output


class TestCalibrateCommand:
    """Test 'calibrate' command."""

    def test_calibrate_single_ticker(self, cli_runner):
        """Test calibrating a single ticker."""
        result = cli_runner.invoke(app, ["calibrate", "GP"])

        assert result.exit_code == 0
        assert "Calibrating GP" in result.output
        assert "Phase 3" in result.output  # Shows it's not yet implemented

    def test_calibrate_all(self, cli_runner):
        """Test calibrating all stocks."""
        result = cli_runner.invoke(app, ["calibrate", "--all"])

        assert result.exit_code == 0
        assert "Calibrating all stocks" in result.output

    def test_calibrate_with_force(self, cli_runner):
        """Test calibrate with force flag."""
        result = cli_runner.invoke(app, ["calibrate", "GP", "--force"])

        assert result.exit_code == 0

    def test_calibrate_no_input_error(self, cli_runner):
        """Test calibrate without input shows error."""
        result = cli_runner.invoke(app, ["calibrate"])

        assert result.exit_code == 1
        assert "Specify a ticker or use --all" in result.output


class TestDataQualityCommand:
    """Test 'data-quality' command group."""

    def test_data_quality_check_ticker(self, cli_runner):
        """Test data quality check for single ticker."""
        result = cli_runner.invoke(app, ["data-quality", "check", "--ticker", "GP"])

        assert result.exit_code == 0
        assert "Data Quality Report" in result.output

    def test_data_quality_check_all(self, cli_runner):
        """Test data quality check for all tickers."""
        result = cli_runner.invoke(app, ["data-quality", "check", "--all"])

        assert result.exit_code == 0
        assert "Quality Report" in result.output

    def test_data_quality_check_with_min_score(self, cli_runner):
        """Test data quality check with minimum score filter."""
        result = cli_runner.invoke(app, ["data-quality", "check", "--all", "--min-score", "0.8"])

        assert result.exit_code == 0

    def test_data_quality_check_with_output(self, cli_runner, temp_output_file):
        """Test data quality check with output file."""
        result = cli_runner.invoke(
            app, ["data-quality", "check", "--ticker", "GP", "--output", temp_output_file]
        )

        assert result.exit_code == 0
        assert "Report saved" in result.output

    def test_data_quality_check_no_input(self, cli_runner):
        """Test data quality check without input."""
        result = cli_runner.invoke(app, ["data-quality", "check"])

        assert result.exit_code == 0
        assert "Specify --ticker or use --all flag" in result.output

    def test_data_quality_details(self, cli_runner):
        """Test data quality details command."""
        result = cli_runner.invoke(app, ["data-quality", "details", "--ticker", "GP"])

        assert result.exit_code == 0
        assert "Detailed Quality Analysis" in result.output

    def test_data_quality_details_with_dates(self, cli_runner):
        """Test data quality details with date range."""
        result = cli_runner.invoke(
            app,
            [
                "data-quality",
                "details",
                "--ticker",
                "GP",
                "--from-date",
                "2024-01-01",
                "--to-date",
                "2024-12-31",
            ],
        )

        assert result.exit_code == 0

    def test_data_quality_summary(self, cli_runner):
        """Test data quality summary command."""
        result = cli_runner.invoke(app, ["data-quality", "summary"])

        assert result.exit_code == 0
        assert "Overall Data Quality Summary" in result.output


class TestVersionCommand:
    """Test 'version' command."""

    def test_version_command(self, cli_runner):
        """Test version command shows version info."""
        result = cli_runner.invoke(app, ["version"])

        assert result.exit_code == 0
        assert "Quant-Flow" in result.output
        assert "0.1.0" in result.output

    def test_version_option(self, cli_runner):
        """Test --version option."""
        result = cli_runner.invoke(app, ["--version"])

        assert result.exit_code == 0
        assert "0.1.0" in result.output


class TestCLIHelp:
    """Test CLI help messages."""

    def test_main_help(self, cli_runner):
        """Test main CLI help."""
        result = cli_runner.invoke(app, ["--help"])

        assert result.exit_code == 0
        assert "Quant-Flow" in result.output
        assert "analyze" in result.output
        assert "batch" in result.output
        assert "calibrate" in result.output
        assert "data-quality" in result.output

    def test_analyze_help(self, cli_runner):
        """Test analyze command help."""
        result = cli_runner.invoke(app, ["analyze", "--help"])

        assert result.exit_code == 0
        assert "Analyze a single stock" in result.output
        assert "--date" in result.output
        assert "--timeframes" in result.output

    def test_batch_help(self, cli_runner):
        """Test batch command help."""
        result = cli_runner.invoke(app, ["batch", "--help"])

        assert result.exit_code == 0
        assert "Analyze multiple stocks" in result.output
        assert "--all" in result.output
        assert "--tickers" in result.output
        assert "--parallel" in result.output

    def test_calibrate_help(self, cli_runner):
        """Test calibrate command help."""
        result = cli_runner.invoke(app, ["calibrate", "--help"])

        assert result.exit_code == 0
        assert "Calibrate stock-specific parameters" in result.output

    def test_data_quality_help(self, cli_runner):
        """Test data-quality command help."""
        result = cli_runner.invoke(app, ["data-quality", "--help"])

        assert result.exit_code == 0
        assert "Data quality" in result.output


class TestCLIErrorHandling:
    """Test CLI error handling."""

    def test_invalid_command(self, cli_runner):
        """Test invalid command shows error."""
        result = cli_runner.invoke(app, ["invalid-command"])

        assert result.exit_code != 0

    def test_missing_required_argument(self, cli_runner):
        """Test missing required argument shows error."""
        result = cli_runner.invoke(app, ["analyze"])

        assert result.exit_code != 0

    def test_invalid_option(self, cli_runner):
        """Test invalid option shows error."""
        result = cli_runner.invoke(app, ["analyze", "GP", "--invalid-option"])

        assert result.exit_code != 0

    def test_nonexistent_file(self, cli_runner):
        """Test batch with nonexistent file shows error."""
        result = cli_runner.invoke(app, ["batch", "--file", "/nonexistent/file.txt"])

        # Click should handle this with appropriate error
        assert result.exit_code != 0
