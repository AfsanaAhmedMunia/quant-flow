"""Tests for SectorManager.

Test Coverage:
- Sector definitions complete
- get_sector() returns correct sector
- get_sector_tickers() returns ticker list
- get_peers() excludes self and returns correct count
- Performance calculation
- Relative strength calculation
- Sector rotation detection
"""

from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock, Mock, patch

import pytest

from src.sectors.manager import SECTORS, SectorManager


@pytest.mark.unit
class TestSectorDefinitions:
    """Tests for sector definitions."""

    def test_sectors_defined(self):
        """Test that sectors are defined."""
        assert len(SECTORS) > 0
        assert "Banking" in SECTORS
        assert "Pharmaceutical" in SECTORS
        assert "Telecommunication" in SECTORS

    def test_sector_has_tickers(self):
        """Test each sector has ticker list."""
        for _sector, tickers in SECTORS.items():
            assert isinstance(tickers, list)
            assert len(tickers) > 0

    def test_banking_sector_stocks(self):
        """Test Banking sector has expected stocks."""
        banking = SECTORS["Banking"]
        assert "DBBL" in banking
        assert "EBL" in banking
        assert "DUTCHBANGLA" in banking

    def test_pharma_sector_stocks(self):
        """Test Pharmaceutical sector has expected stocks."""
        pharma = SECTORS["Pharmaceutical"]
        assert "SQURPHARMA" in pharma
        assert "RENATA" in pharma
        assert "BEXIMCO" in pharma

    def test_telecom_sector_stocks(self):
        """Test Telecommunication sector has GP and ROBI."""
        telecom = SECTORS["Telecommunication"]
        assert "GP" in telecom
        assert "ROBI" in telecom


@pytest.mark.unit
class TestSectorManager:
    """Tests for SectorManager class."""

    def test_initialization(self):
        """Test SectorManager initializes correctly."""
        manager = SectorManager()
        assert manager is not None

    def test_get_sector_valid_ticker(self):
        """Test get_sector returns correct sector."""
        manager = SectorManager()

        assert manager.get_sector("GP") == "Telecommunication"
        assert manager.get_sector("SQURPHARMA") == "Pharmaceutical"
        assert manager.get_sector("DBBL") == "Banking"

    def test_get_sector_case_insensitive(self):
        """Test get_sector works with lowercase."""
        manager = SectorManager()

        assert manager.get_sector("gp") == "Telecommunication"
        assert manager.get_sector("SqUrPhArMa") == "Pharmaceutical"

    def test_get_sector_invalid_ticker(self):
        """Test get_sector returns None for unknown ticker."""
        manager = SectorManager()

        assert manager.get_sector("UNKNOWN") is None
        assert manager.get_sector("INVALID") is None

    def test_get_sector_tickers_valid(self):
        """Test get_sector_tickers returns correct list."""
        manager = SectorManager()

        telecom_tickers = manager.get_sector_tickers("Telecommunication")
        assert isinstance(telecom_tickers, list)
        assert "GP" in telecom_tickers
        assert "ROBI" in telecom_tickers

    def test_get_sector_tickers_invalid(self):
        """Test get_sector_tickers returns empty for invalid sector."""
        manager = SectorManager()

        tickers = manager.get_sector_tickers("InvalidSector")
        assert tickers == []

    def test_get_all_sectors(self):
        """Test get_all_sectors returns all sector names."""
        manager = SectorManager()

        sectors = manager.get_all_sectors()
        assert isinstance(sectors, list)
        assert "Banking" in sectors
        assert "Pharmaceutical" in sectors
        assert len(sectors) > 10

    def test_get_peers_valid_ticker(self):
        """Test get_peers returns peer stocks."""
        manager = SectorManager()

        # GP is in Telecommunication with ROBI
        peers = manager.get_peers("GP", max_peers=3)
        assert isinstance(peers, list)
        assert "ROBI" in peers
        assert "GP" not in peers  # Should exclude self

    def test_get_peers_limits_count(self):
        """Test get_peers respects max_peers limit."""
        manager = SectorManager()

        # Banking has many stocks
        peers = manager.get_peers("DBBL", max_peers=3)
        assert len(peers) <= 3
        assert "DBBL" not in peers

    def test_get_peers_invalid_ticker(self):
        """Test get_peers returns empty for unknown ticker."""
        manager = SectorManager()

        peers = manager.get_peers("UNKNOWN")
        assert peers == []


@pytest.mark.unit
class TestSectorPerformance:
    """Tests for sector performance calculation."""

    @patch("src.sectors.manager.get_db_context")
    def test_get_sector_performance_no_data(self, mock_db_context):
        """Test sector performance with no data."""
        manager = SectorManager()

        mock_session = MagicMock()
        mock_db_context.return_value.__enter__.return_value = mock_session

        # Mock no scrips found
        mock_session.query.return_value.filter_by.return_value.first.return_value = None

        target_date = date.today()
        performance = manager.get_sector_performance(target_date)

        # Should return dict with sectors (may be all zeros)
        assert isinstance(performance, dict)

    @patch("src.sectors.manager.get_db_context")
    def test_get_sector_performance_with_data(self, mock_db_context):
        """Test sector performance calculation with mock data."""
        manager = SectorManager()

        mock_session = MagicMock()
        mock_db_context.return_value.__enter__.return_value = mock_session

        # Mock scrip
        mock_scrip = Mock(id=1, symbol="GP")

        # Mock stock data
        today_data = Mock(close=Decimal("105.00"))
        prev_data = Mock(close=Decimal("100.00"))

        def query_side_effect(*args):
            mock_query = MagicMock()
            mock_query.filter_by.return_value.first.return_value = mock_scrip
            mock_query.filter.return_value.first.return_value = today_data
            mock_query.filter.return_value.order_by.return_value.first.return_value = prev_data
            return mock_query

        mock_session.query.side_effect = query_side_effect

        target_date = date.today()
        performance = manager.get_sector_performance(target_date)

        assert isinstance(performance, dict)


@pytest.mark.unit
class TestRelativeStrength:
    """Tests for relative strength calculation."""

    @patch("src.sectors.manager.get_db_context")
    def test_get_relative_strength_ticker_not_found(self, mock_db_context):
        """Test relative strength with unknown ticker."""
        manager = SectorManager()

        mock_session = MagicMock()
        mock_db_context.return_value.__enter__.return_value = mock_session

        # Mock ticker not found
        mock_session.query.return_value.filter_by.return_value.first.return_value = None

        rs = manager.get_relative_strength("UNKNOWN")

        # Should return neutral (1.0)
        assert rs == 1.0

    def test_get_relative_strength_no_sector(self):
        """Test relative strength for ticker not in any sector."""
        manager = SectorManager()

        rs = manager.get_relative_strength("NOTINSECTOR")

        # Should return neutral (1.0)
        assert rs == 1.0


@pytest.mark.unit
class TestSectorRotation:
    """Tests for sector rotation detection."""

    @patch.object(SectorManager, "get_sector_performance")
    def test_detect_sector_rotation_basic(self, mock_performance):
        """Test sector rotation classification."""
        manager = SectorManager()

        # Mock sector performance
        mock_performance.return_value = {
            "Banking": 0.05,  # +5% (strong)
            "Pharmaceutical": 0.03,  # +3% (strong)
            "Telecommunication": 0.01,  # +1% (neutral)
            "Fuel & Power": -0.01,  # -1% (neutral)
            "Engineering": -0.03,  # -3% (weak)
            "Food & Allied": -0.05,  # -5% (weak)
        }

        target_date = date.today()
        rotation = manager.detect_sector_rotation(target_date)

        assert "strong_sectors" in rotation
        assert "weak_sectors" in rotation
        assert "neutral_sectors" in rotation

        # Should have some in each category
        assert len(rotation["strong_sectors"]) > 0
        assert len(rotation["weak_sectors"]) > 0

    @patch.object(SectorManager, "get_sector_performance")
    def test_detect_sector_rotation_no_data(self, mock_performance):
        """Test sector rotation with no performance data."""
        manager = SectorManager()

        # Mock empty performance
        mock_performance.return_value = {}

        target_date = date.today()
        rotation = manager.detect_sector_rotation(target_date)

        assert rotation["strong_sectors"] == []
        assert rotation["weak_sectors"] == []
        assert rotation["neutral_sectors"] == []


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
