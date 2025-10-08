"""
Unit tests for Agent Service.
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
from sqlalchemy.orm import Session

from app.services.agent_service import AgentService


class TestAgentService:
    """Test cases for Agent Service."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.agent = AgentService()
        self.mock_db = Mock(spec=Session)
    
    def test_classify_query_exact_value(self):
        """Test classification of exact value queries."""
        queries = [
            "What is the tire pressure?",
            "What is the maximum weight?",
            "How much horsepower does it have?",
            "What is the battery capacity?"
        ]
        
        for query in queries:
            result = self.agent.classify_query(query)
            assert result == "exact_value"
    
    def test_classify_query_how_to(self):
        """Test classification of how-to queries."""
        queries = [
            "How to charge the car?",
            "How to maintain the tires?",
            "How to open the trunk?",
            "How to use autopilot?"
        ]
        
        for query in queries:
            result = self.agent.classify_query(query)
            assert result == "how_to"
    
    def test_classify_query_explanation(self):
        """Test classification of explanation queries."""
        queries = [
            "Tell me about tire maintenance",
            "Explain the charging process",
            "Describe the safety features",
            "What are the benefits of autopilot?"
        ]
        
        for query in queries:
            result = self.agent.classify_query(query)
            assert result == "explanation"
    
    def test_classify_query_hybrid(self):
        """Test classification of hybrid queries."""
        queries = [
            "Tell me about tire maintenance and pressure",
            "What is the charging power and how to charge?",
            "Explain the weight capacity and towing"
        ]
        
        for query in queries:
            result = self.agent.classify_query(query)
            assert result == "hybrid"
    
    def test_format_sql_results_success(self):
        """Test formatting successful SQL results."""
        sql_response = {
            "success": True,
            "description": "Tire pressure information",
            "results": [
                {"tire_size": "255/45R19", "pressure": "42 PSI"},
                {"tire_size": "255/45R19", "pressure": "42 PSI"}
            ]
        }
        
        result = self.agent.format_sql_results(sql_response)
        
        assert "Database Results" in result
        assert "Tire pressure information" in result
        assert "tire_size: 255/45R19" in result
        assert "pressure: 42 PSI" in result
    
    def test_format_sql_results_failure(self):
        """Test formatting failed SQL results."""
        sql_response = {
            "success": False,
            "message": "No data found"
        }
        
        result = self.agent.format_sql_results(sql_response)
        
        assert result == ""
    
    def test_create_hybrid_prompt_with_both_sources(self):
        """Test creating hybrid prompt with both SQL and PDF data."""
        query = "Tell me about tire maintenance"
        pdf_chunks = [
            {
                "text": "Check tire pressure monthly",
                "page": 1,
                "similarity": 0.9
            }
        ]
        sql_results = "Database Results:\n- pressure: 42 PSI"
        
        prompt = self.agent.create_hybrid_prompt(query, pdf_chunks, sql_results)
        
        assert "Tell me about tire maintenance" in prompt
        assert "Database Results" in prompt
        assert "Check tire pressure monthly" in prompt
        assert "Q: Tell me about tire maintenance" in prompt
        assert "A:" in prompt
    
    def test_create_hybrid_prompt_with_pdf_only(self):
        """Test creating hybrid prompt with PDF data only."""
        query = "How to maintain tires?"
        pdf_chunks = [
            {
                "text": "Check tire pressure monthly and inspect for wear",
                "page": 1,
                "similarity": 0.9
            }
        ]
        sql_results = ""
        
        prompt = self.agent.create_hybrid_prompt(query, pdf_chunks, sql_results)
        
        assert "How to maintain tires?" in prompt
        assert "Check tire pressure monthly" in prompt
        assert "Database Results" not in prompt
    
    def test_create_hybrid_prompt_with_sql_only(self):
        """Test creating hybrid prompt with SQL data only."""
        query = "What is the tire pressure?"
        pdf_chunks = []
        sql_results = "Database Results:\n- pressure: 42 PSI"
        
        prompt = self.agent.create_hybrid_prompt(query, pdf_chunks, sql_results)
        
        assert "What is the tire pressure?" in prompt
        assert "Database Results" in prompt
        assert "pressure: 42 PSI" in prompt
    
    def test_create_hybrid_prompt_truncates_long_chunks(self):
        """Test that long chunks are truncated."""
        query = "Test query"
        long_text = "A" * 300  # 300 characters
        pdf_chunks = [
            {
                "text": long_text,
                "page": 1,
                "similarity": 0.9
            }
        ]
        sql_results = ""
        
        prompt = self.agent.create_hybrid_prompt(query, pdf_chunks, sql_results)
        
        # Should be truncated to 250 chars + "..."
        assert "A" * 250 + "..." in prompt
        assert len(prompt) < 1000  # Much shorter than original
    
    @patch('app.services.agent_service.get_retrieval_service')
    @patch('app.services.agent_service.get_sql_service')
    def test_process_query_exact_value_sql_success(self, mock_sql_service, mock_retrieval_service):
        """Test processing exact value query with successful SQL."""
        # Mock services
        mock_sql = Mock()
        mock_sql.query.return_value = {
            "success": True,
            "results": [{"pressure": "42 PSI"}],
            "count": 1,
            "query_time": 0.001
        }
        mock_sql_service.return_value = mock_sql
        
        mock_retrieval = Mock()
        mock_retrieval_service.return_value = mock_retrieval
        
        # Create new agent instance to use mocked services
        agent = AgentService()
        agent.sql_service = mock_sql
        agent.retrieval_service = mock_retrieval
        
        query = "What is the tire pressure?"
        
        with patch('app.services.agent_service.ollama') as mock_ollama:
            mock_ollama.chat.return_value = {
                'message': {'content': 'The tire pressure is 42 PSI.'}
            }
            
            result = agent.process_query(query, self.mock_db)
        
        # Should use SQL service
        mock_sql.query.assert_called_once_with(query, self.mock_db)
        
        # Should not use retrieval service
        mock_retrieval.search.assert_not_called()
        
        # Should return result
        assert result["answer"] == "The tire pressure is 42 PSI."
        assert result["tools_used"] == ["sql"]
        assert result["query_type"] == "exact_value"
    
    @patch('app.services.agent_service.get_retrieval_service')
    @patch('app.services.agent_service.get_sql_service')
    def test_process_query_exact_value_sql_fallback(self, mock_sql_service, mock_retrieval_service):
        """Test processing exact value query with SQL fallback to PDF."""
        # Mock services
        mock_sql = Mock()
        mock_sql.query.return_value = {
            "success": False,
            "message": "No data found"
        }
        mock_sql_service.return_value = mock_sql
        
        mock_retrieval = Mock()
        mock_retrieval.search.return_value = [
            {
                "text": "Tire pressure should be 42 PSI",
                "page": 1,
                "document_title": "manual.pdf",
                "similarity": 0.9
            }
        ]
        mock_retrieval_service.return_value = mock_retrieval
        
        # Create new agent instance to use mocked services
        agent = AgentService()
        agent.sql_service = mock_sql
        agent.retrieval_service = mock_retrieval
        
        query = "What is the tire pressure?"
        
        with patch('app.services.agent_service.ollama') as mock_ollama:
            mock_ollama.chat.return_value = {
                'message': {'content': 'According to the manual, tire pressure should be 42 PSI.'}
            }
            
            result = agent.process_query(query, self.mock_db)
        
        # Should try SQL first
        mock_sql.query.assert_called_once_with(query, self.mock_db)
        
        # Should fallback to PDF
        mock_retrieval.search.assert_called_once()
        
        # Should return result
        assert "42 PSI" in result["answer"]
        assert "sql" in result["tools_used"]
        assert "pdf_fallback" in result["tools_used"]
        assert result["query_type"] == "exact_value"
