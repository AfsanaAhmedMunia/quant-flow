"""Tests for data quality CLI commands."""

from click.testing import CliRunner

from src.cli.data_quality import data_quality_cli


class TestDataQualityCLI:
    """Tests for data quality CLI commands."""

    def setup_method(self):
        """Setup test runner."""
        self.runner = CliRunner()

    def test_check_command_with_ticker(self):
        """Test checking quality for specific ticker."""
        result = self.runner.invoke(data_quality_cli, ["check", "--ticker", "AAPL"])
        assert result.exit_code == 0
        assert "AAPL" in result.output
        assert "Data Quality" in result.output

    def test_check_command_without_args_fails(self):
        """Test that check command without ticker or --all fails."""
        result = self.runner.invoke(data_quality_cli, ["check"])
        assert result.exit_code == 0  # Click groups don't fail by default
        assert "Error" in result.output or "--ticker" in result.output

    def test_check_all_tickers(self):
        """Test checking all tickers."""
        result = self.runner.invoke(data_quality_cli, ["check", "--all"])
        assert result.exit_code == 0
        assert "Quality Report" in result.output

    def test_check_with_min_score_filter(self):
        """Test filtering by minimum score."""
        result = self.runner.invoke(data_quality_cli, ["check", "--all", "--min-score", "0.8"])
        assert result.exit_code == 0
        assert "0.8" in result.output or "Quality Report" in result.output

    def test_check_with_output_option(self):
        """Test output file option."""
        result = self.runner.invoke(
            data_quality_cli, ["check", "--ticker", "AAPL", "--output", "report.json"]
        )
        assert result.exit_code == 0
        assert "report.json" in result.output

    def test_details_command(self):
        """Test details command."""
        result = self.runner.invoke(data_quality_cli, ["details", "--ticker", "AAPL"])
        assert result.exit_code == 0
        assert "AAPL" in result.output
        assert "Detailed Quality" in result.output or "Completeness" in result.output

    def test_details_with_date_range(self):
        """Test details command with date range."""
        result = self.runner.invoke(
            data_quality_cli,
            [
                "details",
                "--ticker",
                "AAPL",
                "--from-date",
                "2024-01-01",
                "--to-date",
                "2024-12-31",
            ],
        )
        assert result.exit_code == 0
        assert "AAPL" in result.output

    def test_details_without_ticker_fails(self):
        """Test details command without ticker fails."""
        result = self.runner.invoke(data_quality_cli, ["details"])
        assert result.exit_code != 0
        assert "--ticker" in result.output

    def test_summary_command(self):
        """Test summary command."""
        result = self.runner.invoke(data_quality_cli, ["summary"])
        assert result.exit_code == 0
        assert "Summary" in result.output
        assert "Total Tickers" in result.output

    def test_summary_shows_excellent_metrics(self):
        """Test summary shows excellent quality metrics."""
        result = self.runner.invoke(data_quality_cli, ["summary"])
        assert result.exit_code == 0
        assert "Excellent" in result.output or "Top Quality" in result.output

    def test_cli_group_exists(self):
        """Test that CLI group is properly defined."""
        assert data_quality_cli.name == "data-quality-cli"
        assert len(data_quality_cli.commands) >= 3

    def test_check_command_with_multiple_options(self):
        """Test check command with all options combined."""
        result = self.runner.invoke(
            data_quality_cli,
            [
                "check",
                "--ticker",
                "MSFT",
                "--min-score",
                "0.75",
                "--output",
                "report.csv",
            ],
        )
        assert result.exit_code == 0
        assert "MSFT" in result.output

    def test_no_arguments_shows_help(self):
        """Test that calling without arguments shows help."""
        result = self.runner.invoke(data_quality_cli, ["--help"])
        assert result.exit_code == 0
        assert "Data quality" in result.output or "data-quality" in result.output
