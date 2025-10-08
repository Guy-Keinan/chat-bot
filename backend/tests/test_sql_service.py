"""
Unit tests for SQL Service.
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
from sqlalchemy.orm import Session

from app.services.sql_service import SQLService
from app.models.vehicle_data import VehicleSpec, TireSpec


class TestSQLService:
    """Test cases for SQL Service."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.sql_service = SQLService()
        self.mock_db = Mock(spec=Session)
    
    def test_find_matching_template_exact_match(self):
        """Test finding template with exact keyword match."""
        query = "What is the tire pressure?"
        
        template = self.sql_service.find_matching_template(query)
        
        assert template == "get_tire_pressure"
    
    def test_find_matching_template_partial_match(self):
        """Test finding template with partial keyword match."""
        query = "tire pressure information"
        
        template = self.sql_service.find_matching_template(query)
        
        assert template == "get_tire_pressure"
    
    def test_find_matching_template_multiple_keywords(self):
        """Test finding template with multiple keyword matches."""
        query = "vehicle weight and mass information"
        
        template = self.sql_service.find_matching_template(query)
        
        assert template == "get_vehicle_weight"
    
    def test_find_matching_template_no_match(self):
        """Test finding template with no matching keywords."""
        query = "completely unrelated question"
        
        template = self.sql_service.find_matching_template(query)
        
        assert template is None
    
    def test_find_matching_template_case_insensitive(self):
        """Test that keyword matching is case insensitive."""
        query = "TIRE PRESSURE"
        
        template = self.sql_service.find_matching_template(query)
        
        assert template == "get_tire_pressure"
    
    @patch('app.services.sql_service.get_sql_cache')
    def test_query_with_cache_hit(self, mock_get_cache):
        """Test query with cache hit."""
        # Mock cache
        mock_cache = Mock()
        mock_cache.get.return_value = {
            "success": True,
            "template": "get_tire_pressure",
            "results": [{"pressure": "42 PSI"}],
            "count": 1
        }
        mock_get_cache.return_value = mock_cache
        
        query = "What is the tire pressure?"
        
        result = self.sql_service.query(query, self.mock_db)
        
        # Should return cached result
        assert result["success"] is True
        assert result["template"] == "get_tire_pressure"
        assert result["results"][0]["pressure"] == "42 PSI"
        
        # Should not execute database query
        self.mock_db.query.assert_not_called()
    
    @patch('app.services.sql_service.get_sql_cache')
    def test_query_with_cache_miss(self, mock_get_cache):
        """Test query with cache miss."""
        # Mock cache
        mock_cache = Mock()
        mock_cache.get.return_value = None  # Cache miss
        mock_get_cache.return_value = mock_cache
        
        # Mock database result
        mock_result = Mock()
        mock_result.tire_size = "255/45R19"
        mock_result.recommended_pressure_front_psi = 42
        mock_result.recommended_pressure_rear_psi = 42
        
        self.mock_db.query.return_value.all.return_value = [mock_result]
        
        query = "What is the tire pressure?"
        
        result = self.sql_service.query(query, self.mock_db)
        
        # Should execute database query
        self.mock_db.query.assert_called_once()
        
        # Should cache the result
        mock_cache.set.assert_called_once()
        
        # Should return result
        assert result["success"] is True
        assert result["template"] == "get_tire_pressure"
        assert len(result["results"]) == 1
    
    def test_query_no_matching_template(self):
        """Test query with no matching template."""
        query = "completely unrelated question"
        
        result = self.sql_service.query(query, self.mock_db)
        
        assert result["success"] is False
        assert "No matching data found" in result["message"]
        assert result["results"] == []
    
    def test_execute_query_valid_template(self):
        """Test executing a valid query template."""
        # Mock database result
        mock_result = Mock()
        mock_result.tire_size = "255/45R19"
        mock_result.recommended_pressure_front_psi = 42
        mock_result.recommended_pressure_rear_psi = 42
        
        self.mock_db.query.return_value.all.return_value = [mock_result]
        
        result = self.sql_service.execute_query("get_tire_pressure", self.mock_db)
        
        # Should query the correct model
        self.mock_db.query.assert_called_once_with(TireSpec)
        
        # Should return formatted results
        assert len(result) == 1
        assert result[0]["tire_size"] == "255/45R19"
        assert result[0]["recommended_pressure_front_psi"] == 42
    
    def test_execute_query_invalid_template(self):
        """Test executing an invalid query template."""
        result = self.sql_service.execute_query("invalid_template", self.mock_db)
        
        assert result == []
        self.mock_db.query.assert_not_called()
    
    def test_query_templates_structure(self):
        """Test that query templates have required structure."""
        for template_name, template in self.sql_service.query_templates.items():
            assert "description" in template
            assert "query" in template
            assert "fields" in template
            assert "keywords" in template
            assert isinstance(template["keywords"], list)
            assert len(template["keywords"]) > 0
