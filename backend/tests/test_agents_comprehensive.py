"""
Comprehensive tests for V2 Multi-Agent System
Tests all agents: Research, SQL, MCP, and Orchestrator
"""
import pytest
import asyncio
from unittest.mock import Mock, patch, AsyncMock
from sqlalchemy.orm import Session
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Import our agents
from app.agents.research_agent import ResearchAgent
from app.agents.sql_agent import SQLAgent
from app.agents.mcp_agent import MCPAgent
from app.agents.orchestrator import AgentOrchestrator
from app.core.config import settings


class TestResearchAgent:
    """Test Research Agent functionality"""
    
    def setup_method(self):
        """Setup for each test"""
        self.research_agent = ResearchAgent()
        
    def test_research_agent_initialization(self):
        """Test Research Agent initializes correctly"""
        assert self.research_agent.name == "Research Agent"
        assert "PDF documents" in self.research_agent.description
        assert "pdf_search" in self.research_agent.tools
        
    def test_research_agent_has_llm(self):
        """Test Research Agent has LLM configured"""
        assert self.research_agent.llm is not None
        assert hasattr(self.research_agent, 'llm')
        
    def test_add_document(self):
        """Test adding document to Research Agent"""
        test_content = "This is a test document about Tesla charging."
        doc_name = "test_doc"
        
        self.research_agent.add_document(doc_name, test_content)
        
        assert doc_name in self.research_agent.documents
        assert len(self.research_agent.documents[doc_name]) > 0
        
    def test_find_relevant_chunks_keyword_search(self):
        """Test keyword search functionality"""
        # Add test document
        test_content = "Tesla Model Y has excellent charging capabilities. The charging time is fast."
        self.research_agent.add_document("test_doc", test_content)
        
        # Search for relevant chunks
        query = "Tesla charging"
        chunks = self.research_agent._find_relevant_chunks(query)
        
        assert len(chunks) > 0
        assert chunks[0]['type'] == 'pdf'
        assert chunks[0]['similarity'] > 0
        
    @pytest.mark.asyncio
    async def test_process_query_with_documents(self):
        """Test processing query with documents available"""
        # Add test document
        test_content = "Tesla Model Y charging instructions: Connect the charger to the vehicle."
        self.research_agent.add_document("test_doc", test_content)
        
        # Mock LLM response
        with patch.object(self.research_agent, '_call_llm') as mock_llm:
            mock_llm.return_value = "Based on the document, Tesla Model Y charging involves connecting the charger."
            
            result = await self.research_agent.process_query("How do I charge a Tesla?")
            
            assert result['answer'] is not None
            assert result['sources'] is not None
            assert result['metadata']['agent'] == "Research Agent"
            assert result['metadata']['query_type'] == "research"
            
    @pytest.mark.asyncio
    async def test_process_query_no_documents(self):
        """Test processing query with no documents"""
        # Ensure no documents
        self.research_agent.documents = {}
        
        # Mock LLM response
        with patch.object(self.research_agent, '_call_llm') as mock_llm:
            mock_llm.return_value = "I don't have any documents to search through."
            
            result = await self.research_agent.process_query("How do I charge a Tesla?")
            
            assert result['answer'] is not None
            assert len(result['sources']) == 0
            assert result['metadata']['documents_searched'] == 0


class TestSQLAgent:
    """Test SQL Agent functionality"""
    
    def setup_method(self):
        """Setup for each test"""
        self.sql_agent = SQLAgent()
        
    def test_sql_agent_initialization(self):
        """Test SQL Agent initializes correctly"""
        assert self.sql_agent.name == "SQL Agent"
        assert "vehicle specifications" in self.sql_agent.description
        assert "sql_query" in self.sql_agent.tools
        
    def test_sql_agent_has_llm(self):
        """Test SQL Agent has LLM configured"""
        assert self.sql_agent.llm is not None
        assert hasattr(self.sql_agent, 'llm')
        
    def test_allowed_tables(self):
        """Test SQL Agent has correct allowed tables"""
        expected_tables = ['vehicle_specs', 'tire_specs', 'charging_specs', 
                          'maintenance_schedule', 'warranty_info']
        assert self.sql_agent.allowed_tables == expected_tables
        
    @pytest.mark.asyncio
    async def test_generate_sql_from_query(self):
        """Test SQL generation from natural language"""
        query = "What is the tire pressure for Tesla Model Y?"
        
        # Mock LLM response
        with patch.object(self.sql_agent.llm, 'ainvoke') as mock_llm:
            mock_llm.return_value.content = "SELECT * FROM tire_specs WHERE model LIKE '%Tesla%' LIMIT 10"
            
            sql = await self.sql_agent._generate_sql_from_query(query)
            
            assert "SELECT" in sql
            assert "tire_specs" in sql
            assert "LIMIT" in sql
            
    @pytest.mark.asyncio
    async def test_process_query_sql_success(self):
        """Test SQL Agent processing query with successful SQL execution"""
        query = "What is the warranty period for Tesla?"
        
        # Mock database and LLM
        mock_db = Mock()
        mock_db.execute.return_value.fetchall.return_value = [
            ("Tesla Model Y", "4 years", "50000 miles")
        ]
        
        with patch.object(self.sql_agent, '_generate_sql_from_query') as mock_gen:
            mock_gen.return_value = "SELECT * FROM warranty_info WHERE model LIKE '%Tesla%' LIMIT 10"
            
            result = await self.sql_agent.process_query(query, {'db': mock_db})
            
            assert result['answer'] is not None
            assert result['metadata']['agent'] == "SQL Agent"
            assert result['metadata']['query_type'] == "sql"
            
    @pytest.mark.asyncio
    async def test_process_query_sql_error(self):
        """Test SQL Agent handling SQL errors"""
        query = "Invalid query that causes SQL error"
        
        mock_db = Mock()
        mock_db.execute.side_effect = Exception("SQL Error")
        
        with patch.object(self.sql_agent, '_generate_sql_from_query') as mock_gen:
            mock_gen.return_value = "INVALID SQL"
            
            result = await self.sql_agent.process_query(query, {'db': mock_db})
            
            assert "error" in result['answer'].lower() or "sorry" in result['answer'].lower()


class TestMCPAgent:
    """Test MCP Agent functionality"""
    
    def setup_method(self):
        """Setup for each test"""
        self.mcp_agent = MCPAgent()
        
    def test_mcp_agent_initialization(self):
        """Test MCP Agent initializes correctly"""
        assert self.mcp_agent.name == "MCP Agent"
        assert "vehicle safety data" in self.mcp_agent.description
        assert "nhtsa_api" in self.mcp_agent.tools
        
    def test_mcp_agent_has_llm(self):
        """Test MCP Agent has LLM configured"""
        assert self.mcp_agent.llm is not None
        assert hasattr(self.mcp_agent, 'llm')
        
    def test_base_url(self):
        """Test MCP Agent has correct NHTSA base URL"""
        assert self.mcp_agent.base_url == "https://api.nhtsa.gov"
        
    @pytest.mark.asyncio
    async def test_make_api_request_success(self):
        """Test successful API request to NHTSA"""
        with patch('aiohttp.ClientSession.get') as mock_get:
            mock_response = AsyncMock()
            mock_response.json.return_value = {"Count": 1, "Results": [{"id": 1}]}
            mock_response.raise_for_status.return_value = None
            mock_get.return_value.__aenter__.return_value = mock_response
            
            result = await self.mcp_agent._make_api_request("/test")
            
            assert result == {"Count": 1, "Results": [{"id": 1}]}
            
    @pytest.mark.asyncio
    async def test_get_tesla_recalls(self):
        """Test getting Tesla recalls from NHTSA"""
        with patch.object(self.mcp_agent, '_make_api_request') as mock_request:
            mock_request.return_value = {"Count": 2, "Results": [
                {"Component": "Battery", "Summary": "Battery issue"},
                {"Component": "Brakes", "Summary": "Brake issue"}
            ]}
            
            result = await self.mcp_agent.get_tesla_recalls("Model Y", "2022")
            
            assert result["Count"] == 2
            assert len(result["Results"]) == 2
            
    @pytest.mark.asyncio
    async def test_process_query_recalls(self):
        """Test processing recall query"""
        with patch.object(self.mcp_agent, 'get_tesla_recalls') as mock_recalls:
            mock_recalls.return_value = {"Count": 1, "Results": [
                {"Component": "Battery", "Summary": "Battery recall"}
            ]}
            
            result = await self.mcp_agent.process_query("Are there any recalls for Tesla Model Y?")
            
            assert "recall" in result['answer'].lower()
            assert result['sources'][0]['type'] == 'external_api'
            assert result['sources'][0]['source'] == 'NHTSA'
            
    @pytest.mark.asyncio
    async def test_process_query_complaints(self):
        """Test processing complaints query"""
        with patch.object(self.mcp_agent, 'get_tesla_complaints') as mock_complaints:
            mock_complaints.return_value = {"Count": 5}
            
            result = await self.mcp_agent.process_query("Any complaints about Tesla Model Y?")
            
            assert "complaint" in result['answer'].lower()
            assert result['sources'][0]['data_type'] == 'complaint'


class TestAgentOrchestrator:
    """Test Agent Orchestrator functionality"""
    
    def setup_method(self):
        """Setup for each test"""
        self.orchestrator = AgentOrchestrator()
        
    def test_orchestrator_initialization(self):
        """Test Orchestrator initializes correctly"""
        assert len(self.orchestrator.agents) == 3
        assert 'research' in self.orchestrator.agents
        assert 'sql' in self.orchestrator.agents
        assert 'mcp' in self.orchestrator.agents
        
    def test_orchestrator_has_llm(self):
        """Test Orchestrator has LLM configured"""
        assert self.orchestrator.llm is not None
        assert hasattr(self.orchestrator, 'llm')
        
    def test_agents_are_proper_types(self):
        """Test all agents are correct types"""
        assert isinstance(self.orchestrator.agents['research'], ResearchAgent)
        assert isinstance(self.orchestrator.agents['sql'], SQLAgent)
        assert isinstance(self.orchestrator.agents['mcp'], MCPAgent)
        
    @pytest.mark.asyncio
    async def test_select_agent_research_query(self):
        """Test agent selection for research queries"""
        query = "How do I charge my Tesla Model Y?"
        
        with patch.object(self.orchestrator.llm, 'ainvoke') as mock_llm:
            mock_llm.return_value.content = "research"
            
            selected_agent = await self.orchestrator._select_agent(query)
            
            assert selected_agent == self.orchestrator.agents['research']
            
    @pytest.mark.asyncio
    async def test_select_agent_sql_query(self):
        """Test agent selection for SQL queries"""
        query = "What is the tire pressure for Tesla Model Y?"
        
        with patch.object(self.orchestrator.llm, 'ainvoke') as mock_llm:
            mock_llm.return_value.content = "sql"
            
            selected_agent = await self.orchestrator._select_agent(query)
            
            assert selected_agent == self.orchestrator.agents['sql']
            
    @pytest.mark.asyncio
    async def test_select_agent_mcp_query(self):
        """Test agent selection for MCP queries"""
        query = "Are there any recalls for Tesla Model Y?"
        
        with patch.object(self.orchestrator.llm, 'ainvoke') as mock_llm:
            mock_llm.return_value.content = "mcp"
            
            selected_agent = await self.orchestrator._select_agent(query)
            
            assert selected_agent == self.orchestrator.agents['mcp']
            
    @pytest.mark.asyncio
    async def test_process_query_success(self):
        """Test orchestrator processing query successfully"""
        query = "How do I charge my Tesla?"
        context = {}
        
        # Mock agent selection and processing
        with patch.object(self.orchestrator, '_select_agent') as mock_select:
            mock_agent = Mock()
            mock_agent.process_query = AsyncMock(return_value={
                'answer': 'Connect the charger to your Tesla.',
                'sources': [],
                'metadata': {'agent': 'Research Agent'}
            })
            mock_select.return_value = mock_agent
            
            result = await self.orchestrator.process_query(query, context)
            
            assert result['answer'] is not None
            assert result['sources'] is not None
            assert result['metadata'] is not None
            
    @pytest.mark.asyncio
    async def test_process_query_error(self):
        """Test orchestrator handling errors"""
        query = "Test query"
        context = {}
        
        with patch.object(self.orchestrator, '_select_agent') as mock_select:
            mock_select.side_effect = Exception("Agent selection error")
            
            result = await self.orchestrator.process_query(query, context)
            
            assert "error" in result['answer'].lower() or "sorry" in result['answer'].lower()


# Integration tests
class TestAgentIntegration:
    """Integration tests for agent system"""
    
    @pytest.mark.asyncio
    async def test_full_research_workflow(self):
        """Test complete research workflow"""
        research_agent = ResearchAgent()
        
        # Add document
        research_agent.add_document("test_doc", "Tesla Model Y charging is fast and efficient.")
        
        # Mock LLM
        with patch.object(research_agent, '_call_llm') as mock_llm:
            mock_llm.return_value = "Tesla Model Y charging is fast and efficient."
            
            result = await research_agent.process_query("How fast is Tesla charging?")
            
            assert result['answer'] is not None
            assert result['sources'] is not None
            assert len(result['sources']) > 0
            
    @pytest.mark.asyncio
    async def test_orchestrator_with_real_agents(self):
        """Test orchestrator with real agent instances"""
        orchestrator = AgentOrchestrator()
        
        # Add document to research agent
        orchestrator.agents['research'].add_document("test_doc", "Tesla warranty is 4 years.")
        
        # Mock LLM for agent selection
        with patch.object(orchestrator.llm, 'ainvoke') as mock_llm:
            mock_llm.return_value.content = "research"
            
            result = await orchestrator.process_query("What is the Tesla warranty?")
            
            assert result['answer'] is not None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
