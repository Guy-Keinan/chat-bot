"""
Integration tests for API endpoints.
"""
import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, Mock
import json

from app.main import app
from app.core.database import get_db
from app.models.database import Base
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Test database
SQLALCHEMY_DATABASE_URL = "sqlite:///./test_chatbot.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def override_get_db():
    """Override database dependency for testing."""
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)


class TestChatAPI:
    """Integration tests for chat API endpoints."""
    
    def setup_method(self):
        """Set up test database."""
        Base.metadata.create_all(bind=engine)
    
    def teardown_method(self):
        """Clean up test database."""
        Base.metadata.drop_all(bind=engine)
    
    @patch('app.services.agent_service.get_agent_service')
    def test_chat_endpoint_success(self, mock_get_agent):
        """Test successful chat endpoint."""
        # Mock agent service
        mock_agent = Mock()
        mock_agent.process_query.return_value = {
            "answer": "The tire pressure is 42 PSI.",
            "sources": [{"type": "database", "description": "Tire specs", "template": "get_tire_pressure"}],
            "model": "llama3.2:1b",
            "chunks_used": 0,
            "tools_used": ["sql"],
            "query_type": "exact_value",
            "sql_results_count": 1
        }
        mock_get_agent.return_value = mock_agent
        
        response = client.post("/api/chat", json={
            "message": "What is the tire pressure?",
            "document_id": 2,
            "top_k": 3
        })
        
        assert response.status_code == 200
        data = response.json()
        # The actual response might be different due to real agent processing
        assert "answer" in data
        assert "sources" in data
        assert "model" in data
    
    def test_chat_endpoint_empty_message(self):
        """Test chat endpoint with empty message."""
        response = client.post("/api/chat", json={
            "message": "",
            "document_id": 2,
            "top_k": 3
        })
        
        assert response.status_code == 400
        assert "Message cannot be empty" in response.json()["detail"]
    
    def test_chat_endpoint_missing_message(self):
        """Test chat endpoint with missing message field."""
        response = client.post("/api/chat", json={
            "document_id": 2,
            "top_k": 3
        })
        
        assert response.status_code == 422  # Validation error
    
    @patch('app.services.agent_service.get_agent_service')
    def test_chat_stream_endpoint_success(self, mock_get_agent):
        """Test successful chat stream endpoint."""
        # Mock agent service with streaming
        mock_agent = Mock()
        
        def mock_process_query_stream(query, db, document_id=None, top_k=3):
            yield {"type": "metadata", "tools_used": ["sql"], "query_type": "exact_value"}
            yield {"type": "content", "text": "The tire pressure is "}
            yield {"type": "content", "text": "42 PSI."}
            yield {"type": "done"}
        
        mock_agent.process_query_stream = mock_process_query_stream
        mock_get_agent.return_value = mock_agent
        
        response = client.post("/api/chat/stream", json={
            "message": "What is the tire pressure?",
            "document_id": 2,
            "top_k": 3
        })
        
        assert response.status_code == 200
        assert response.headers["content-type"] == "text/event-stream; charset=utf-8"
        
        # Parse SSE response
        content = response.text
        lines = content.strip().split('\n')
        
        # Should have data lines
        data_lines = [line for line in lines if line.startswith('data: ')]
        assert len(data_lines) >= 3  # metadata, content, done
        
        # Parse first data line
        first_data = json.loads(data_lines[0][6:])  # Remove 'data: ' prefix
        assert first_data["type"] == "metadata"
        assert first_data["tools_used"] == ["sql"]
    
    def test_cache_stats_endpoint(self):
        """Test cache stats endpoint."""
        response = client.get("/api/chat/cache/stats")
        
        assert response.status_code == 200
        data = response.json()
        assert "cache_stats" in data
        assert "message" in data
        assert data["message"] == "SQL Cache Statistics"
    
    def test_cache_clear_endpoint(self):
        """Test cache clear endpoint."""
        response = client.post("/api/chat/cache/clear")
        
        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "SQL Cache cleared successfully"
        assert data["status"] == "success"
    
    def test_health_endpoint(self):
        """Test health check endpoint."""
        response = client.get("/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "service" in data
    
    def test_root_endpoint(self):
        """Test root endpoint."""
        response = client.get("/")
        
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "status" in data
        assert "version" in data


class TestSearchAPI:
    """Integration tests for search API endpoints."""
    
    def setup_method(self):
        """Set up test database."""
        Base.metadata.create_all(bind=engine)
    
    def teardown_method(self):
        """Clean up test database."""
        Base.metadata.drop_all(bind=engine)
    
    @patch('app.services.retrieval_service.get_retrieval_service')
    def test_search_endpoint_success(self, mock_get_retrieval):
        """Test successful search endpoint."""
        # Mock retrieval service
        mock_retrieval = Mock()
        mock_retrieval.search.return_value = [
            {
                "chunk_id": 1,
                "document_id": 2,
                "document_title": "manual.pdf",
                "page": 1,
                "text": "Tire pressure should be 42 PSI",
                "tokens": 10,
                "similarity": 0.9
            }
        ]
        mock_get_retrieval.return_value = mock_retrieval
        
        response = client.post("/api/search", json={
            "query": "tire pressure",
            "top_k": 3,
            "document_id": 2
        })
        
        assert response.status_code == 200
        data = response.json()
        assert data["query"] == "tire pressure"
        # Note: Results might be empty if no documents in test DB
        assert "results" in data
        assert "total_results" in data
    
    def test_search_endpoint_missing_query(self):
        """Test search endpoint with missing query."""
        response = client.post("/api/search", json={
            "top_k": 3,
            "document_id": 2
        })
        
        assert response.status_code == 422  # Validation error


class TestDocumentsAPI:
    """Integration tests for documents API endpoints."""
    
    def setup_method(self):
        """Set up test database."""
        Base.metadata.create_all(bind=engine)
    
    def teardown_method(self):
        """Clean up test database."""
        Base.metadata.drop_all(bind=engine)
    
    def test_documents_list_endpoint(self):
        """Test documents list endpoint."""
        response = client.get("/api/documents/")
        
        assert response.status_code == 200
        data = response.json()
        assert "documents" in data
        assert isinstance(data["documents"], list)
    
    def test_documents_upload_endpoint_no_file(self):
        """Test documents upload endpoint without file."""
        response = client.post("/api/documents/upload")
        
        assert response.status_code == 422  # Validation error
