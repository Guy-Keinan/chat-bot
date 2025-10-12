"""
Comprehensive tests for ChatServiceV2
Tests the integration between orchestrator, agents, and database
"""
import pytest
import asyncio
from unittest.mock import Mock, patch, AsyncMock, MagicMock
from sqlalchemy.orm import Session

from app.services.chat_service_v2 import ChatServiceV2
from app.agents.orchestrator import AgentOrchestrator
from app.agents.research_agent import ResearchAgent
from app.agents.sql_agent import SQLAgent
from app.agents.mcp_agent import MCPAgent
from app.models.database import Document
from app.core.database import get_db


class TestChatServiceV2:
    """Test ChatServiceV2 functionality"""
    
    def setup_method(self):
        """Setup for each test"""
        self.chat_service = ChatServiceV2()
        
    def test_chat_service_initialization(self):
        """Test ChatServiceV2 initializes correctly"""
        assert hasattr(self.chat_service, 'orchestrator')
        assert isinstance(self.chat_service.orchestrator, AgentOrchestrator)
        
    def test_orchestrator_has_all_agents(self):
        """Test orchestrator has all required agents"""
        orchestrator = self.chat_service.orchestrator
        
        assert 'research' in orchestrator.agents
        assert 'sql' in orchestrator.agents
        assert 'mcp' in orchestrator.agents
        
        assert isinstance(orchestrator.agents['research'], ResearchAgent)
        assert isinstance(orchestrator.agents['sql'], SQLAgent)
        assert isinstance(orchestrator.agents['mcp'], MCPAgent)
        
    @pytest.mark.asyncio
    async def test_process_query_basic(self):
        """Test basic query processing without documents"""
        query = "Hello, how are you?"
        context = {"conversation_id": "test_1"}
        
        # Mock orchestrator response
        with patch.object(self.chat_service.orchestrator, 'process_query') as mock_process:
            mock_process.return_value = {
                "answer": "Hello! I'm doing well, thank you for asking.",
                "sources": [],
                "metadata": {
                    "agent": "Research Agent",
                    "query_type": "research",
                    "documents_searched": 0
                }
            }
            
            result = await self.chat_service.process_query(query, context)
            
            assert result["answer"] is not None
            assert result["sources"] == []
            assert result["metadata"]["agent"] == "Research Agent"
            
    @pytest.mark.asyncio
    async def test_process_query_with_documents(self):
        """Test query processing with documents loaded"""
        query = "How do I charge my Tesla Model Y?"
        context = {"conversation_id": "test_2"}
        
        # Mock database with documents
        mock_db = Mock(spec=Session)
        mock_doc1 = Mock()
        mock_doc1.id = 1
        mock_doc1.title = "Tesla Model Y Manual"
        mock_doc1.source = "model_y_manual.pdf"
        
        mock_doc2 = Mock()
        mock_doc2.id = 2
        mock_doc2.title = "Charging Guide"
        mock_doc2.source = "charging_guide.pdf"
        
        mock_db.query.return_value.all.return_value = [mock_doc1, mock_doc2]
        
        # Mock PDF service
        with patch('app.services.chat_service_v2.pdf_service.extract_text_from_pdf') as mock_extract:
            mock_extract.return_value = [
                {"text": "Tesla Model Y charging instructions", "page": 1},
                {"text": "Connect the charger to the vehicle", "page": 2}
            ]
            
            with patch('app.services.chat_service_v2.pdf_service.chunk_text') as mock_chunk:
                mock_chunk.return_value = ["Tesla charging", "Connect charger"]
                
                # Mock orchestrator response
                with patch.object(self.chat_service.orchestrator, 'process_query') as mock_process:
                    mock_process.return_value = {
                        "answer": "To charge your Tesla Model Y, connect the charger to the vehicle.",
                        "sources": [
                            {
                                "type": "pdf",
                                "document_title": "Tesla Model Y Manual",
                                "page": 1,
                                "similarity": 0.95
                            }
                        ],
                        "metadata": {
                            "agent": "Research Agent",
                            "query_type": "research",
                            "documents_searched": 2
                        }
                    }
                    
                    result = await self.chat_service.process_query(query, context)
                    
                    assert result["answer"] is not None
                    assert len(result["sources"]) > 0
                    assert result["sources"][0]["document_title"] == "Tesla Model Y Manual"
                    assert result["metadata"]["documents_searched"] == 2
                    
    @pytest.mark.asyncio
    async def test_process_query_sql_agent_selected(self):
        """Test query processing when SQL agent is selected"""
        query = "What is the warranty period for Tesla Model Y?"
        context = {"conversation_id": "test_3"}
        
        # Mock orchestrator response (SQL agent)
        with patch.object(self.chat_service.orchestrator, 'process_query') as mock_process:
            mock_process.return_value = {
                "answer": "The warranty period for Tesla Model Y is 4 years or 50,000 miles.",
                "sources": [],
                "metadata": {
                    "agent": "SQL Agent",
                    "query_type": "sql",
                    "sql_query": "SELECT * FROM warranty_info WHERE model LIKE '%Tesla%'"
                }
            }
            
            result = await self.chat_service.process_query(query, context)
            
            assert result["answer"] is not None
            assert result["metadata"]["agent"] == "SQL Agent"
            assert result["metadata"]["query_type"] == "sql"
            
    @pytest.mark.asyncio
    async def test_process_query_mcp_agent_selected(self):
        """Test query processing when MCP agent is selected"""
        query = "Are there any recalls for Tesla Model Y?"
        context = {"conversation_id": "test_4"}
        
        # Mock orchestrator response (MCP agent)
        with patch.object(self.chat_service.orchestrator, 'process_query') as mock_process:
            mock_process.return_value = {
                "answer": "Based on NHTSA data, there are currently 2 recalls for Tesla Model Y.",
                "sources": [
                    {
                        "type": "external_api",
                        "source": "NHTSA",
                        "data_type": "recall",
                        "count": 2
                    }
                ],
                "metadata": {
                    "agent": "MCP Agent",
                    "query_type": "mcp",
                    "external_api": "NHTSA"
                }
            }
            
            result = await self.chat_service.process_query(query, context)
            
            assert result["answer"] is not None
            assert result["metadata"]["agent"] == "MCP Agent"
            assert result["metadata"]["query_type"] == "mcp"
            assert len(result["sources"]) > 0
            assert result["sources"][0]["source"] == "NHTSA"
            
    @pytest.mark.asyncio
    async def test_process_query_error_handling(self):
        """Test error handling in query processing"""
        query = "Test query that causes error"
        context = {"conversation_id": "test_5"}
        
        # Mock orchestrator to raise exception
        with patch.object(self.chat_service.orchestrator, 'process_query') as mock_process:
            mock_process.side_effect = Exception("Test error")
            
            result = await self.chat_service.process_query(query, context)
            
            assert "error" in result["answer"].lower() or "sorry" in result["answer"].lower()
            assert result["sources"] == []
            assert result["metadata"]["error"] == "Test error"
            
    @pytest.mark.asyncio
    async def test_load_documents_to_research_agent(self):
        """Test loading documents into research agent"""
        # Mock database with documents
        mock_db = Mock(spec=Session)
        mock_doc = Mock()
        mock_doc.id = 1
        mock_doc.title = "Test Manual"
        mock_doc.source = "test.pdf"
        
        mock_db.query.return_value.all.return_value = [mock_doc]
        
        # Mock PDF service
        with patch('app.services.chat_service_v2.pdf_service.extract_text_from_pdf') as mock_extract:
            mock_extract.return_value = [
                {"text": "Test content", "page": 1},
                {"text": "More test content", "page": 2}
            ]
            
            with patch('app.services.chat_service_v2.pdf_service.chunk_text') as mock_chunk:
                mock_chunk.return_value = ["Test content", "More test content"]
                
                await self.chat_service._load_documents_to_research_agent(mock_db)
                
                # Verify research agent has documents
                research_agent = self.chat_service.orchestrator.agents['research']
                assert len(research_agent.documents) > 0
                
    @pytest.mark.asyncio
    async def test_load_documents_no_documents(self):
        """Test loading when no documents exist"""
        mock_db = Mock(spec=Session)
        mock_db.query.return_value.all.return_value = []
        
        await self.chat_service._load_documents_to_research_agent(mock_db)
        
        # Verify research agent has no documents
        research_agent = self.chat_service.orchestrator.agents['research']
        assert len(research_agent.documents) == 0
        
    @pytest.mark.asyncio
    async def test_load_documents_pdf_error(self):
        """Test loading documents when PDF processing fails"""
        mock_db = Mock(spec=Session)
        mock_doc = Mock()
        mock_doc.id = 1
        mock_doc.title = "Test Manual"
        mock_doc.source = "test.pdf"
        
        mock_db.query.return_value.all.return_value = [mock_doc]
        
        # Mock PDF service to raise exception
        with patch('app.services.chat_service_v2.pdf_service.extract_text_from_pdf') as mock_extract:
            mock_extract.side_effect = Exception("PDF processing error")
            
            # Should not raise exception, should handle gracefully
            await self.chat_service._load_documents_to_research_agent(mock_db)
            
    @pytest.mark.asyncio
    async def test_process_query_stream_basic(self):
        """Test streaming query processing"""
        query = "Tell me about Tesla"
        context = {"conversation_id": "test_6"}
        
        # Mock orchestrator response
        with patch.object(self.chat_service.orchestrator, 'process_query') as mock_process:
            mock_process.return_value = {
                "answer": "Tesla is an electric vehicle company that makes cars like the Model Y.",
                "sources": [],
                "metadata": {"agent": "Research Agent"}
            }
            
            # Collect streaming results
            results = []
            async for result in self.chat_service.process_query_stream(query, context):
                results.append(result)
                
            assert len(results) > 0
            
            # Check result types
            result_types = [r["type"] for r in results]
            assert "metadata" in result_types
            assert "sources" in result_types
            assert "content" in result_types
            assert "done" in result_types
            
            # Check content is streamed word by word
            content_results = [r for r in results if r["type"] == "content"]
            assert len(content_results) > 0
            
    @pytest.mark.asyncio
    async def test_process_query_stream_with_sources(self):
        """Test streaming with sources"""
        query = "How do I charge my Tesla?"
        context = {"conversation_id": "test_7"}
        
        # Mock orchestrator response with sources
        with patch.object(self.chat_service.orchestrator, 'process_query') as mock_process:
            mock_process.return_value = {
                "answer": "Connect the charger to your Tesla.",
                "sources": [
                    {
                        "type": "pdf",
                        "document_title": "Tesla Manual",
                        "page": 1,
                        "similarity": 0.9
                    }
                ],
                "metadata": {"agent": "Research Agent"}
            }
            
            # Collect streaming results
            results = []
            async for result in self.chat_service.process_query_stream(query, context):
                results.append(result)
                
            # Find sources result
            sources_result = next((r for r in results if r["type"] == "sources"), None)
            assert sources_result is not None
            assert len(sources_result["data"]) > 0
            assert sources_result["data"][0]["document_title"] == "Tesla Manual"
            
    @pytest.mark.asyncio
    async def test_process_query_stream_error(self):
        """Test streaming error handling"""
        query = "Test query that causes error"
        context = {"conversation_id": "test_8"}
        
        # Mock orchestrator to raise exception
        with patch.object(self.chat_service.orchestrator, 'process_query') as mock_process:
            mock_process.side_effect = Exception("Streaming error")
            
            # Collect streaming results
            results = []
            async for result in self.chat_service.process_query_stream(query, context):
                results.append(result)
                
            assert len(results) > 0
            
            # Check error is handled
            content_results = [r for r in results if r["type"] == "content"]
            assert len(content_results) > 0
            assert "error" in content_results[0]["data"].lower()
            
    def test_format_orchestrator_response(self):
        """Test formatting orchestrator response"""
        orchestrator_response = {
            "answer": "Test answer",
            "sources": [
                {
                    "type": "pdf",
                    "document_title": "Test Manual",
                    "page": 1,
                    "similarity": 0.95
                }
            ],
            "metadata": {
                "agent": "Research Agent",
                "query_type": "research"
            }
        }
        
        formatted = self.chat_service._format_orchestrator_response(orchestrator_response)
        
        assert formatted["answer"] == "Test answer"
        assert formatted["sources"][0]["document_title"] == "Test Manual"
        assert formatted["sources"][0]["page"] == 1
        assert formatted["metadata"]["agent"] == "Research Agent"
        
    def test_format_orchestrator_response_empty_sources(self):
        """Test formatting orchestrator response with empty sources"""
        orchestrator_response = {
            "answer": "Test answer",
            "sources": [],
            "metadata": {
                "agent": "Research Agent",
                "query_type": "research"
            }
        }
        
        formatted = self.chat_service._format_orchestrator_response(orchestrator_response)
        
        assert formatted["answer"] == "Test answer"
        assert formatted["sources"] == []
        assert formatted["metadata"]["agent"] == "Research Agent"


class TestChatServiceV2Integration:
    """Integration tests for ChatServiceV2"""
    
    @pytest.mark.asyncio
    async def test_full_workflow_with_documents(self):
        """Test complete workflow with documents"""
        chat_service = ChatServiceV2()
        
        # Mock database with documents
        mock_db = Mock(spec=Session)
        mock_doc = Mock()
        mock_doc.id = 1
        mock_doc.title = "Tesla Manual"
        mock_doc.source = "manual.pdf"
        
        mock_db.query.return_value.all.return_value = [mock_doc]
        
        # Mock PDF processing
        with patch('app.services.chat_service_v2.pdf_service.extract_text_from_pdf') as mock_extract:
            mock_extract.return_value = [
                {"text": "Tesla charging instructions", "page": 1}
            ]
            
            with patch('app.services.chat_service_v2.pdf_service.chunk_text') as mock_chunk:
                mock_chunk.return_value = ["Tesla charging"]
                
                # Test query
                query = "How do I charge my Tesla?"
                context = {"conversation_id": "integration_test"}
                
                result = await chat_service.process_query(query, context)
                
                assert result["answer"] is not None
                assert result["sources"] is not None
                assert result["metadata"] is not None
                
    @pytest.mark.asyncio
    async def test_streaming_workflow(self):
        """Test complete streaming workflow"""
        chat_service = ChatServiceV2()
        
        query = "Tell me about Tesla"
        context = {"conversation_id": "streaming_test"}
        
        # Mock orchestrator
        with patch.object(chat_service.orchestrator, 'process_query') as mock_process:
            mock_process.return_value = {
                "answer": "Tesla makes electric vehicles.",
                "sources": [],
                "metadata": {"agent": "Research Agent"}
            }
            
            # Test streaming
            results = []
            async for result in chat_service.process_query_stream(query, context):
                results.append(result)
                
            assert len(results) > 0
            assert any(r["type"] == "done" for r in results)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
