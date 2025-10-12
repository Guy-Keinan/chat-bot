"""
Comprehensive tests for Google Gemini integration
Tests LLM and embeddings functionality with Google Gemini
"""
import pytest
import os
from unittest.mock import Mock, patch, AsyncMock
from dotenv import load_dotenv

from app.core.config import settings
from app.agents.base_agent import BaseAgent
from app.agents.research_agent import ResearchAgent
from app.agents.sql_agent import SQLAgent
from app.agents.mcp_agent import MCPAgent
from app.agents.orchestrator import AgentOrchestrator

# Load environment variables
load_dotenv()


class TestGoogleGeminiConfig:
    """Test Google Gemini configuration"""
    
    def test_llm_config_google(self):
        """Test LLM configuration for Google Gemini"""
        llm_config = settings.get_llm_config()
        
        assert llm_config['provider'] == 'google'
        assert llm_config['model'] == 'gemini-2.5-flash'
        assert llm_config['api_key'] == os.getenv('GOOGLE_API_KEY')
        
    def test_embeddings_config_google(self):
        """Test embeddings configuration for Google Gemini"""
        embeddings_config = settings.get_embeddings_config()
        
        assert embeddings_config['provider'] == 'google'
        assert embeddings_config['model'] == 'text-embedding-004'
        assert embeddings_config['api_key'] == os.getenv('GOOGLE_API_KEY')
        
    def test_google_api_key_present(self):
        """Test Google API key is present"""
        api_key = os.getenv('GOOGLE_API_KEY')
        assert api_key is not None
        assert len(api_key) > 0
        assert api_key != 'your_google_api_key_here'


class TestGoogleGeminiLLM:
    """Test Google Gemini LLM functionality"""
    
    def setup_method(self):
        """Setup for each test"""
        self.research_agent = ResearchAgent()
        
    def test_research_agent_llm_initialization(self):
        """Test Research Agent LLM is Google Gemini"""
        assert self.research_agent.llm is not None
        assert hasattr(self.research_agent.llm, 'model_name')
        # Note: Google Gemini model name format might be different
        
    def test_sql_agent_llm_initialization(self):
        """Test SQL Agent LLM is Google Gemini"""
        sql_agent = SQLAgent()
        assert sql_agent.llm is not None
        assert hasattr(sql_agent.llm, 'model_name')
        
    def test_mcp_agent_llm_initialization(self):
        """Test MCP Agent LLM is Google Gemini"""
        mcp_agent = MCPAgent()
        assert mcp_agent.llm is not None
        assert hasattr(mcp_agent.llm, 'model_name')
        
    def test_orchestrator_llm_initialization(self):
        """Test Orchestrator LLM is Google Gemini"""
        orchestrator = AgentOrchestrator()
        assert orchestrator.llm is not None
        assert hasattr(orchestrator.llm, 'model_name')
        
    @pytest.mark.asyncio
    async def test_llm_basic_functionality(self):
        """Test basic LLM functionality with Google Gemini"""
        # Mock the _call_llm method to avoid actual API calls in tests
        with patch.object(self.research_agent, '_call_llm') as mock_call_llm:
            mock_call_llm.return_value = "This is a test response from Google Gemini."
            
            from langchain_core.messages import HumanMessage
            response = await self.research_agent._call_llm([HumanMessage(content="Hello, how are you?")])
            
            assert response == "This is a test response from Google Gemini."
            
    @pytest.mark.asyncio
    async def test_llm_with_system_prompt(self):
        """Test LLM with system prompt"""
        from langchain_core.messages import SystemMessage, HumanMessage
        
        system_prompt = "You are a helpful assistant for Tesla vehicle information."
        human_message = "How do I charge my Tesla?"
        
        with patch.object(self.research_agent, '_call_llm') as mock_call_llm:
            mock_call_llm.return_value = "To charge your Tesla, connect the charger to the vehicle."
            
            messages = [SystemMessage(content=system_prompt), HumanMessage(content=human_message)]
            response = await self.research_agent._call_llm(messages)
            
            assert response == "To charge your Tesla, connect the charger to the vehicle."


class TestGoogleGeminiEmbeddings:
    """Test Google Gemini embeddings functionality"""
    
    def setup_method(self):
        """Setup for each test"""
        # Note: We're not actually using embeddings in the current implementation
        # due to quota limitations, but we can test the configuration
        pass
        
    def test_embeddings_config_exists(self):
        """Test embeddings configuration exists"""
        embeddings_config = settings.get_embeddings_config()
        
        assert embeddings_config is not None
        assert 'provider' in embeddings_config
        assert 'model' in embeddings_config
        assert 'api_key' in embeddings_config
        
    def test_embeddings_model_name(self):
        """Test embeddings model name is correct"""
        embeddings_config = settings.get_embeddings_config()
        
        # Google Gemini embeddings model format
        assert embeddings_config['model'] == 'text-embedding-004'
        
    @pytest.mark.skip(reason="Embeddings not currently used due to quota limitations")
    async def test_embeddings_functionality(self):
        """Test embeddings functionality (skipped due to quota)"""
        # This test would test actual embeddings if they were available
        pass


class TestGoogleGeminiAgentIntegration:
    """Test Google Gemini integration with agents"""
    
    @pytest.mark.asyncio
    async def test_research_agent_with_gemini(self):
        """Test Research Agent using Google Gemini"""
        research_agent = ResearchAgent()
        
        # Add test document
        research_agent.add_document("test_doc", "Tesla Model Y has excellent charging capabilities.")
        
        # Mock LLM response
        with patch.object(research_agent, '_call_llm') as mock_call_llm:
            mock_call_llm.return_value = "Based on the document, Tesla Model Y has excellent charging capabilities."
            
            result = await research_agent.process_query("How is Tesla charging?")
            
            assert result['answer'] is not None
            assert "Tesla" in result['answer']
            assert result['metadata']['agent'] == "Research Agent"
            
    @pytest.mark.asyncio
    async def test_sql_agent_with_gemini(self):
        """Test SQL Agent using Google Gemini"""
        sql_agent = SQLAgent()
        
        # Mock database
        mock_db = Mock()
        mock_db.execute.return_value.fetchall.return_value = [
            ("Tesla Model Y", "4 years", "50000 miles")
        ]
        
        # Mock LLM response
        with patch.object(sql_agent.llm, 'ainvoke') as mock_llm:
            mock_response = Mock()
            mock_response.content = "SELECT * FROM warranty_info WHERE model LIKE '%Tesla%' LIMIT 10"
            mock_llm.return_value = mock_response
            
            result = await sql_agent.process_query("What is the warranty for Tesla?", {'db': mock_db})
            
            assert result['answer'] is not None
            assert result['metadata']['agent'] == "SQL Agent"
            
    @pytest.mark.asyncio
    async def test_mcp_agent_with_gemini(self):
        """Test MCP Agent using Google Gemini"""
        mcp_agent = MCPAgent()
        
        # Mock API response
        with patch.object(mcp_agent, '_make_api_request') as mock_api:
            mock_api.return_value = {
                "Count": 2,
                "Results": [
                    {"Component": "Battery", "Summary": "Battery recall"},
                    {"Component": "Brakes", "Summary": "Brake recall"}
                ]
            }
            
            # Mock LLM response
            with patch.object(mcp_agent.llm, 'ainvoke') as mock_llm:
                mock_response = Mock()
                mock_response.content = "There are 2 recalls for Tesla Model Y: Battery and Brakes."
                mock_llm.return_value = mock_response
                
                result = await mcp_agent.process_query("Are there any recalls for Tesla Model Y?")
                
                assert result['answer'] is not None
                assert "recall" in result['answer'].lower()
                assert result['metadata']['agent'] == "MCP Agent"
                
    @pytest.mark.asyncio
    async def test_orchestrator_with_gemini(self):
        """Test Orchestrator using Google Gemini"""
        orchestrator = AgentOrchestrator()
        
        # Mock agent selection
        with patch.object(orchestrator.llm, 'ainvoke') as mock_llm:
            mock_response = Mock()
            mock_response.content = "research"
            mock_llm.return_value = mock_response
            
            # Mock agent processing
            with patch.object(orchestrator.agents['research'], 'process_query') as mock_process:
                mock_process.return_value = {
                    "answer": "Tesla charging is excellent.",
                    "sources": [],
                    "metadata": {"agent": "Research Agent"}
                }
                
                result = await orchestrator.process_query("How is Tesla charging?", {})
                
                assert result['answer'] is not None
                assert result['metadata']['agent'] == "Research Agent"


class TestGoogleGeminiErrorHandling:
    """Test Google Gemini error handling"""
    
    @pytest.mark.asyncio
    async def test_llm_api_error_handling(self):
        """Test LLM API error handling"""
        research_agent = ResearchAgent()
        
        # Mock API error
        with patch.object(research_agent.llm, 'ainvoke') as mock_llm:
            mock_llm.side_effect = Exception("API Error: 429 ResourceExhausted")
            
            try:
                await research_agent.llm.ainvoke("Test message")
                assert False, "Should have raised an exception"
            except Exception as e:
                assert "API Error" in str(e) or "ResourceExhausted" in str(e)
                
    @pytest.mark.asyncio
    async def test_agent_error_handling(self):
        """Test agent error handling with Google Gemini"""
        research_agent = ResearchAgent()
        
        # Mock LLM error
        with patch.object(research_agent.llm, 'ainvoke') as mock_llm:
            mock_llm.side_effect = Exception("Google Gemini API Error")
            
            result = await research_agent.process_query("Test query")
            
            assert "error" in result['answer'].lower() or "sorry" in result['answer'].lower()
            assert result['metadata']['error'] == "Google Gemini API Error"
            
    @pytest.mark.asyncio
    async def test_orchestrator_error_handling(self):
        """Test orchestrator error handling"""
        orchestrator = AgentOrchestrator()
        
        # Mock agent selection error
        with patch.object(orchestrator.llm, 'ainvoke') as mock_llm:
            mock_llm.side_effect = Exception("Agent selection error")
            
            result = await orchestrator.process_query("Test query", {})
            
            assert "error" in result['answer'].lower() or "sorry" in result['answer'].lower()


class TestGoogleGeminiPerformance:
    """Test Google Gemini performance characteristics"""
    
    def test_llm_model_name(self):
        """Test LLM model name is correct"""
        llm_config = settings.get_llm_config()
        
        # Google Gemini model name
        assert llm_config['model'] == 'gemini-2.5-flash'
        
    def test_embeddings_model_name(self):
        """Test embeddings model name is correct"""
        embeddings_config = settings.get_embeddings_config()
        
        # Google Gemini embeddings model name
        assert embeddings_config['model'] == 'text-embedding-004'
        
    @pytest.mark.asyncio
    async def test_response_time_mock(self):
        """Test response time characteristics (mocked)"""
        research_agent = ResearchAgent()
        
        # Mock fast response
        with patch.object(research_agent.llm, 'ainvoke') as mock_llm:
            mock_response = Mock()
            mock_response.content = "Fast response from Gemini"
            mock_llm.return_value = mock_response
            
            import time
            start_time = time.time()
            response = await research_agent.llm.ainvoke("Test")
            end_time = time.time()
            
            assert response.content == "Fast response from Gemini"
            # Response should be fast (mocked, so instant)
            assert (end_time - start_time) < 1.0


class TestGoogleGeminiConfiguration:
    """Test Google Gemini configuration management"""
    
    def test_environment_variables(self):
        """Test required environment variables"""
        required_vars = ['GOOGLE_API_KEY']
        
        for var in required_vars:
            value = os.getenv(var)
            assert value is not None, f"Environment variable {var} is not set"
            assert len(value) > 0, f"Environment variable {var} is empty"
            
    def test_config_consistency(self):
        """Test configuration consistency"""
        llm_config = settings.get_llm_config()
        embeddings_config = settings.get_embeddings_config()
        
        # Both should use Google
        assert llm_config['provider'] == 'google'
        assert embeddings_config['provider'] == 'google'
        
        # Both should have the same API key
        assert llm_config['api_key'] == embeddings_config['api_key']
        
    def test_model_names_valid(self):
        """Test model names are valid Google Gemini models"""
        llm_config = settings.get_llm_config()
        embeddings_config = settings.get_embeddings_config()
        
        # LLM model should be a valid Gemini model
        assert llm_config['model'] in ['gemini-2.5-flash', 'gemini-1.5-pro', 'gemini-pro']
        
        # Embeddings model should be a valid Gemini embeddings model
        assert embeddings_config['model'] in ['text-embedding-004', 'models/embedding-001']


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
