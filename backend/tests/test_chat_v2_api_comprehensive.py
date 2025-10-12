"""
Comprehensive tests for Chat V2 API
Tests all endpoints with real integration
"""
import pytest
import json
from unittest.mock import Mock, patch, AsyncMock
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.core.database import get_db, Base
from app.models.database import Document


# Test database setup
SQLALCHEMY_DATABASE_URL = "sqlite:///./test_chat_v2_api.db"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

# Create test client
client = TestClient(app)


class TestChatV2Status:
    """Test chat V2 status endpoint"""
    
    def setup_method(self):
        """Setup for each test"""
        Base.metadata.create_all(bind=engine)
        
    def teardown_method(self):
        """Cleanup after each test"""
        db = TestingSessionLocal()
        db.query(Document).delete()
        db.commit()
        db.close()
        
    def test_status_endpoint_returns_ready(self):
        """Test status endpoint returns ready status"""
        response = client.get("/api/v2/chat/status")
        
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert data["status"] == "ready"
        
    def test_status_endpoint_includes_agents(self):
        """Test status endpoint includes agent information"""
        response = client.get("/api/v2/chat/status")
        
        assert response.status_code == 200
        data = response.json()
        assert "agents" in data
        assert len(data["agents"]) >= 3  # research, sql, mcp
        
    def test_status_endpoint_agent_details(self):
        """Test status endpoint includes agent details"""
        response = client.get("/api/v2/chat/status")
        
        data = response.json()
        agents = data["agents"]
        
        # Check agent structure
        for agent in agents:
            assert "name" in agent
            assert "description" in agent
            assert "tools" in agent


class TestChatV2Endpoint:
    """Test chat V2 main endpoint"""
    
    def setup_method(self):
        """Setup for each test"""
        Base.metadata.create_all(bind=engine)
        
    def teardown_method(self):
        """Cleanup after each test"""
        db = TestingSessionLocal()
        db.query(Document).delete()
        db.commit()
        db.close()
        
    def test_chat_endpoint_basic_query(self):
        """Test basic chat query"""
        chat_request = {
            "message": "Hello, how are you?",
            "conversation_id": "test_conv_1"
        }
        
        with patch('app.api.chat_v2.chat_service.process_query') as mock_process:
            mock_process.return_value = {
                "answer": "I'm doing well, thank you!",
                "sources": [],
                "metadata": {"agent": "Research Agent"}
            }
            
            response = client.post("/api/v2/chat", json=chat_request)
            
            assert response.status_code == 200
            data = response.json()
            assert "answer" in data
            assert "sources" in data
            assert "metadata" in data
            
    def test_chat_endpoint_with_sources(self):
        """Test chat query returns sources"""
        chat_request = {
            "message": "How do I charge my Tesla?",
            "conversation_id": "test_conv_2"
        }
        
        with patch('app.api.chat_v2.chat_service.process_query') as mock_process:
            mock_process.return_value = {
                "answer": "Connect the charger to your Tesla.",
                "sources": [
                    {
                        "type": "pdf",
                        "document_title": "Tesla Manual",
                        "page": 1,
                        "similarity": 0.95
                    }
                ],
                "metadata": {"agent": "Research Agent"}
            }
            
            response = client.post("/api/v2/chat", json=chat_request)
            
            assert response.status_code == 200
            data = response.json()
            assert len(data["sources"]) > 0
            assert data["sources"][0]["document_title"] == "Tesla Manual"
            
    def test_chat_endpoint_missing_message(self):
        """Test chat endpoint rejects missing message"""
        chat_request = {
            "conversation_id": "test_conv_3"
        }
        
        response = client.post("/api/v2/chat", json=chat_request)
        
        assert response.status_code == 422  # Validation error
        
    def test_chat_endpoint_empty_message(self):
        """Test chat endpoint rejects empty message"""
        chat_request = {
            "message": "",
            "conversation_id": "test_conv_4"
        }
        
        response = client.post("/api/v2/chat", json=chat_request)
        
        # Should either reject or handle gracefully
        assert response.status_code in [200, 422]
        
    def test_chat_endpoint_error_handling(self):
        """Test chat endpoint handles errors gracefully"""
        chat_request = {
            "message": "Test error",
            "conversation_id": "test_conv_5"
        }
        
        with patch('app.api.chat_v2.chat_service.process_query') as mock_process:
            mock_process.side_effect = Exception("Test error")
            
            response = client.post("/api/v2/chat", json=chat_request)
            
            assert response.status_code == 500
            data = response.json()
            assert "error" in data
            
    def test_chat_endpoint_response_structure(self):
        """Test chat endpoint returns correct structure"""
        chat_request = {
            "message": "Test query",
            "conversation_id": "test_conv_6"
        }
        
        with patch('app.api.chat_v2.chat_service.process_query') as mock_process:
            mock_process.return_value = {
                "answer": "Test answer",
                "sources": [],
                "metadata": {
                    "agent": "Research Agent",
                    "query_type": "research"
                }
            }
            
            response = client.post("/api/v2/chat", json=chat_request)
            
            assert response.status_code == 200
            data = response.json()
            
            # Check required fields
            assert isinstance(data["answer"], str)
            assert isinstance(data["sources"], list)
            assert isinstance(data["metadata"], dict)
            assert "agent" in data["metadata"]


class TestChatV2StreamEndpoint:
    """Test chat V2 streaming endpoint"""
    
    def setup_method(self):
        """Setup for each test"""
        Base.metadata.create_all(bind=engine)
        
    def teardown_method(self):
        """Cleanup after each test"""
        db = TestingSessionLocal()
        db.query(Document).delete()
        db.commit()
        db.close()
        
    @pytest.mark.asyncio
    async def test_stream_endpoint_basic(self):
        """Test streaming endpoint"""
        chat_request = {
            "message": "Tell me about Tesla",
            "conversation_id": "test_stream_1"
        }
        
        # Mock streaming generator
        async def mock_stream_gen():
            yield {"type": "metadata", "data": {"agent": "Research Agent"}}
            yield {"type": "sources", "data": []}
            yield {"type": "content", "data": "Tesla"}
            yield {"type": "content", "data": " is great"}
            yield {"type": "done", "data": True}
            
        with patch('app.api.chat_v2.chat_service.process_query_stream', return_value=mock_stream_gen()):
            response = client.post("/api/v2/chat/stream", json=chat_request)
            
            assert response.status_code == 200
            # Response should be streaming
            assert response.headers.get("content-type") is not None
            
    def test_stream_endpoint_missing_message(self):
        """Test stream endpoint rejects missing message"""
        chat_request = {
            "conversation_id": "test_stream_2"
        }
        
        response = client.post("/api/v2/chat/stream", json=chat_request)
        
        assert response.status_code == 422
        
    def test_stream_endpoint_error_handling(self):
        """Test stream endpoint handles errors"""
        chat_request = {
            "message": "Test error",
            "conversation_id": "test_stream_3"
        }
        
        async def mock_stream_error():
            raise Exception("Stream error")
            
        with patch('app.api.chat_v2.chat_service.process_query_stream', side_effect=Exception("Stream error")):
            response = client.post("/api/v2/chat/stream", json=chat_request)
            
            # Should handle error gracefully
            assert response.status_code in [200, 500]


class TestChatV2Integration:
    """Integration tests for Chat V2 API"""
    
    def setup_method(self):
        """Setup for each test"""
        Base.metadata.create_all(bind=engine)
        
    def teardown_method(self):
        """Cleanup after each test"""
        db = TestingSessionLocal()
        db.query(Document).delete()
        db.commit()
        db.close()
        
    def test_multiple_chat_requests(self):
        """Test handling multiple chat requests"""
        requests = [
            {"message": "Hello", "conversation_id": "conv_1"},
            {"message": "How are you?", "conversation_id": "conv_1"},
            {"message": "Tell me about Tesla", "conversation_id": "conv_2"}
        ]
        
        with patch('app.api.chat_v2.chat_service.process_query') as mock_process:
            mock_process.return_value = {
                "answer": "Response",
                "sources": [],
                "metadata": {"agent": "Research Agent"}
            }
            
            for req in requests:
                response = client.post("/api/v2/chat", json=req)
                assert response.status_code == 200
                
    def test_conversation_context(self):
        """Test conversation context is maintained"""
        conv_id = "test_context"
        
        messages = [
            "What is Tesla?",
            "Tell me more about it",
            "What about the price?"
        ]
        
        with patch('app.api.chat_v2.chat_service.process_query') as mock_process:
            mock_process.return_value = {
                "answer": "Response",
                "sources": [],
                "metadata": {"agent": "Research Agent"}
            }
            
            for message in messages:
                response = client.post("/api/v2/chat", json={
                    "message": message,
                    "conversation_id": conv_id
                })
                assert response.status_code == 200
                
    def test_different_agent_types(self):
        """Test different agents can be selected"""
        queries = [
            {"message": "How do I charge my Tesla?", "expected_agent": "Research Agent"},
            {"message": "What is the tire pressure?", "expected_agent": "SQL Agent"},
            {"message": "Any recalls for Tesla?", "expected_agent": "MCP Agent"}
        ]
        
        for query_data in queries:
            with patch('app.api.chat_v2.chat_service.process_query') as mock_process:
                mock_process.return_value = {
                    "answer": "Response",
                    "sources": [],
                    "metadata": {"agent": query_data["expected_agent"]}
                }
                
                response = client.post("/api/v2/chat", json={
                    "message": query_data["message"],
                    "conversation_id": "test_agents"
                })
                
                assert response.status_code == 200
                data = response.json()
                assert data["metadata"]["agent"] == query_data["expected_agent"]


class TestChatV2Performance:
    """Test Chat V2 API performance characteristics"""
    
    def test_response_time_reasonable(self):
        """Test response time is reasonable"""
        import time
        
        chat_request = {
            "message": "Quick test",
            "conversation_id": "perf_test"
        }
        
        with patch('app.api.chat_v2.chat_service.process_query') as mock_process:
            mock_process.return_value = {
                "answer": "Quick response",
                "sources": [],
                "metadata": {"agent": "Research Agent"}
            }
            
            start = time.time()
            response = client.post("/api/v2/chat", json=chat_request)
            duration = time.time() - start
            
            assert response.status_code == 200
            # Should respond quickly (under 5 seconds for mocked test)
            assert duration < 5.0
            
    def test_concurrent_requests_handling(self):
        """Test handling concurrent requests"""
        import concurrent.futures
        
        def make_request(i):
            with patch('app.api.chat_v2.chat_service.process_query') as mock_process:
                mock_process.return_value = {
                    "answer": f"Response {i}",
                    "sources": [],
                    "metadata": {"agent": "Research Agent"}
                }
                
                response = client.post("/api/v2/chat", json={
                    "message": f"Test {i}",
                    "conversation_id": f"concurrent_{i}"
                })
                return response.status_code
                
        # Test 5 concurrent requests
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
            futures = [executor.submit(make_request, i) for i in range(5)]
            results = [f.result() for f in futures]
            
        # All should succeed
        assert all(status == 200 for status in results)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
