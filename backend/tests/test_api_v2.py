"""
Comprehensive tests for V2 API endpoints
Tests chat and documents endpoints with various scenarios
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
from app.models.vehicle_data import VehicleSpec, TireSpec, ChargingSpec, MaintenanceSchedule, WarrantyInfo
from app.services.chat_service_v2 import ChatServiceV2
from app.agents.orchestrator import AgentOrchestrator


# Test database setup
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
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


class TestChatV2API:
    """Test V2 Chat API endpoints"""
    
    def setup_method(self):
        """Setup for each test"""
        # Create tables
        Base.metadata.create_all(bind=engine)
        
        # Clear test data
        db = TestingSessionLocal()
        db.query(Document).delete()
        db.commit()
        db.close()
        
    def teardown_method(self):
        """Cleanup after each test"""
        db = TestingSessionLocal()
        db.query(Document).delete()
        db.commit()
        db.close()
        
    def test_chat_status_endpoint(self):
        """Test chat status endpoint"""
        response = client.get("/api/v2/chat/status")
        
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "agents" in data
        assert data["status"] == "ready"
        
    def test_chat_endpoint_basic(self):
        """Test basic chat endpoint"""
        chat_data = {
            "message": "Hello, how are you?",
            "conversation_id": "test_conv_1"
        }
        
        # Mock the chat service
        with patch('app.api.chat_v2.chat_service') as mock_service:
            mock_service.process_query.return_value = {
                "answer": "Hello! I'm doing well, thank you for asking.",
                "sources": [],
                "metadata": {"agent": "Research Agent"}
            }
            
            response = client.post("/api/v2/chat", json=chat_data)
            
            assert response.status_code == 200
            data = response.json()
            assert "answer" in data
            assert "sources" in data
            assert "metadata" in data
            
    def test_chat_endpoint_with_documents(self):
        """Test chat endpoint with documents available"""
        # Add test document
        db = TestingSessionLocal()
        test_doc = Document(
            title="Test Tesla Manual",
            source="test_manual.pdf",
            content="Tesla Model Y charging instructions..."
        )
        db.add(test_doc)
        db.commit()
        db.close()
        
        chat_data = {
            "message": "How do I charge my Tesla?",
            "conversation_id": "test_conv_2"
        }
        
        with patch('app.api.chat_v2.chat_service') as mock_service:
            mock_service.process_query.return_value = {
                "answer": "To charge your Tesla, connect the charger...",
                "sources": [
                    {
                        "type": "pdf",
                        "document_title": "Test Tesla Manual",
                        "page": 1,
                        "similarity": 0.95
                    }
                ],
                "metadata": {"agent": "Research Agent"}
            }
            
            response = client.post("/api/v2/chat", json=chat_data)
            
            assert response.status_code == 200
            data = response.json()
            assert len(data["sources"]) > 0
            assert data["sources"][0]["document_title"] == "Test Tesla Manual"
            
    def test_chat_endpoint_missing_message(self):
        """Test chat endpoint with missing message"""
        chat_data = {
            "conversation_id": "test_conv_3"
        }
        
        response = client.post("/api/v2/chat", json=chat_data)
        
        assert response.status_code == 422  # Validation error
        
    def test_chat_endpoint_invalid_data(self):
        """Test chat endpoint with invalid data"""
        response = client.post("/api/v2/chat", json={"invalid": "data"})
        
        assert response.status_code == 422
        
    @pytest.mark.asyncio
    async def test_chat_stream_endpoint(self):
        """Test streaming chat endpoint"""
        chat_data = {
            "message": "Tell me about Tesla charging",
            "conversation_id": "test_conv_4"
        }
        
        # Mock streaming response
        async def mock_stream():
            yield {"type": "metadata", "data": {"agent": "Research Agent"}}
            yield {"type": "sources", "data": []}
            yield {"type": "content", "data": "Tesla charging"}
            yield {"type": "content", "data": " is fast"}
            yield {"type": "done", "data": True}
            
        with patch('app.api.chat_v2.chat_service.process_query_stream', return_value=mock_stream()):
            response = client.post("/api/v2/chat/stream", json=chat_data)
            
            assert response.status_code == 200
            assert "text/plain" in response.headers["content-type"]
            
    def test_chat_endpoint_error_handling(self):
        """Test chat endpoint error handling"""
        chat_data = {
            "message": "Test error handling",
            "conversation_id": "test_conv_5"
        }
        
        with patch('app.api.chat_v2.chat_service') as mock_service:
            mock_service.process_query.side_effect = Exception("Test error")
            
            response = client.post("/api/v2/chat", json=chat_data)
            
            assert response.status_code == 500
            data = response.json()
            assert "error" in data


class TestDocumentsV2API:
    """Test V2 Documents API endpoints"""
    
    def setup_method(self):
        """Setup for each test"""
        Base.metadata.create_all(bind=engine)
        
        # Clear test data
        db = TestingSessionLocal()
        db.query(Document).delete()
        db.commit()
        db.close()
        
    def teardown_method(self):
        """Cleanup after each test"""
        db = TestingSessionLocal()
        db.query(Document).delete()
        db.commit()
        db.close()
        
    def test_list_documents_empty(self):
        """Test listing documents when none exist"""
        response = client.get("/api/v2/documents/list")
        
        assert response.status_code == 200
        data = response.json()
        assert data["documents"] == []
        assert data["count"] == 0
        
    def test_list_documents_with_data(self):
        """Test listing documents with existing data"""
        # Add test documents
        db = TestingSessionLocal()
        doc1 = Document(title="Manual 1", source="manual1.pdf", content="Content 1")
        doc2 = Document(title="Manual 2", source="manual2.pdf", content="Content 2")
        db.add_all([doc1, doc2])
        db.commit()
        db.close()
        
        response = client.get("/api/v2/documents/list")
        
        assert response.status_code == 200
        data = response.json()
        assert data["count"] == 2
        assert len(data["documents"]) == 2
        
    def test_upload_pdf_success(self):
        """Test successful PDF upload"""
        # Create test PDF content
        pdf_content = b"%PDF-1.4\n1 0 obj\n<<\n/Type /Catalog\n/Pages 2 0 R\n>>\nendobj"
        
        files = {"file": ("test.pdf", pdf_content, "application/pdf")}
        
        # Mock PDF processing
        with patch('app.api.documents_v2.pdf_service.extract_text_from_pdf') as mock_extract:
            mock_extract.return_value = [
                {"text": "Page 1 content about Tesla charging", "page": 1},
                {"text": "Page 2 content about Tesla maintenance", "page": 2}
            ]
            
            with patch('app.api.documents_v2.pdf_service.chunk_text') as mock_chunk:
                mock_chunk.return_value = ["Tesla charging", "Tesla maintenance"]
                
                response = client.post("/api/v2/documents/upload", files=files)
                
                assert response.status_code == 200
                data = response.json()
                assert "document_id" in data
                assert data["title"] == "test.pdf"
                assert data["page_count"] == 2
                
    def test_upload_pdf_no_file(self):
        """Test PDF upload without file"""
        response = client.post("/api/v2/documents/upload")
        
        assert response.status_code == 422
        
    def test_upload_pdf_invalid_file(self):
        """Test PDF upload with invalid file"""
        files = {"file": ("test.txt", b"Not a PDF", "text/plain")}
        
        response = client.post("/api/v2/documents/upload", files=files)
        
        assert response.status_code == 400
        data = response.json()
        assert "error" in data
        
    def test_upload_pdf_processing_error(self):
        """Test PDF upload with processing error"""
        pdf_content = b"%PDF-1.4\n1 0 obj\n<<\n/Type /Catalog\n/Pages 2 0 R\n>>\nendobj"
        files = {"file": ("test.pdf", pdf_content, "application/pdf")}
        
        with patch('app.api.documents_v2.pdf_service.extract_text_from_pdf') as mock_extract:
            mock_extract.side_effect = Exception("PDF processing error")
            
            response = client.post("/api/v2/documents/upload", files=files)
            
            assert response.status_code == 500
            data = response.json()
            assert "error" in data


class TestChatServiceV2Integration:
    """Test ChatServiceV2 integration"""
    
    def setup_method(self):
        """Setup for each test"""
        self.chat_service = ChatServiceV2()
        
    def test_chat_service_initialization(self):
        """Test ChatServiceV2 initializes correctly"""
        assert hasattr(self.chat_service, 'orchestrator')
        assert isinstance(self.chat_service.orchestrator, AgentOrchestrator)
        
    @pytest.mark.asyncio
    async def test_process_query_basic(self):
        """Test basic query processing"""
        query = "Hello, how are you?"
        context = {"conversation_id": "test_1"}
        
        with patch.object(self.chat_service.orchestrator, 'process_query') as mock_process:
            mock_process.return_value = {
                "answer": "Hello! I'm doing well.",
                "sources": [],
                "metadata": {"agent": "Research Agent"}
            }
            
            result = await self.chat_service.process_query(query, context)
            
            assert result["answer"] is not None
            assert result["sources"] is not None
            assert result["metadata"] is not None
            
    @pytest.mark.asyncio
    async def test_process_query_with_documents(self):
        """Test query processing with documents"""
        query = "How do I charge my Tesla?"
        context = {"conversation_id": "test_2"}
        
        # Mock database
        mock_db = Mock()
        mock_doc = Mock()
        mock_doc.id = 1
        mock_doc.title = "Tesla Manual"
        mock_doc.source = "manual.pdf"
        mock_db.query.return_value.all.return_value = [mock_doc]
        
        with patch.object(self.chat_service, 'get_db') as mock_get_db:
            mock_get_db.return_value.__enter__.return_value = mock_db
            
            with patch.object(self.chat_service.orchestrator, 'process_query') as mock_process:
                mock_process.return_value = {
                    "answer": "Connect the charger to your Tesla.",
                    "sources": [{"type": "pdf", "document_title": "Tesla Manual", "page": 1}],
                    "metadata": {"agent": "Research Agent"}
                }
                
                result = await self.chat_service.process_query(query, context)
                
                assert len(result["sources"]) > 0
                assert result["sources"][0]["document_title"] == "Tesla Manual"
                
    @pytest.mark.asyncio
    async def test_process_query_stream(self):
        """Test streaming query processing"""
        query = "Tell me about Tesla"
        context = {"conversation_id": "test_3"}
        
        with patch.object(self.chat_service.orchestrator, 'process_query') as mock_process:
            mock_process.return_value = {
                "answer": "Tesla is an electric vehicle company.",
                "sources": [],
                "metadata": {"agent": "Research Agent"}
            }
            
            # Collect streaming results
            results = []
            async for result in self.chat_service.process_query_stream(query, context):
                results.append(result)
                
            assert len(results) > 0
            assert any(r["type"] == "metadata" for r in results)
            assert any(r["type"] == "content" for r in results)
            assert any(r["type"] == "done" for r in results)


class TestDatabaseIntegration:
    """Test database integration with V2 API"""
    
    def setup_method(self):
        """Setup for each test"""
        Base.metadata.create_all(bind=engine)
        
        # Clear test data
        db = TestingSessionLocal()
        db.query(Document).delete()
        db.query(VehicleSpec).delete()
        db.query(TireSpec).delete()
        db.query(ChargingSpec).delete()
        db.query(MaintenanceSchedule).delete()
        db.query(WarrantyInfo).delete()
        db.commit()
        db.close()
        
    def teardown_method(self):
        """Cleanup after each test"""
        db = TestingSessionLocal()
        db.query(Document).delete()
        db.query(VehicleSpec).delete()
        db.query(TireSpec).delete()
        db.query(ChargingSpec).delete()
        db.query(MaintenanceSchedule).delete()
        db.query(WarrantyInfo).delete()
        db.commit()
        db.close()
        
    def test_document_crud_operations(self):
        """Test document CRUD operations"""
        db = TestingSessionLocal()
        
        # Create
        doc = Document(
            title="Test Manual",
            source="test.pdf",
            content="Test content about Tesla"
        )
        db.add(doc)
        db.commit()
        doc_id = doc.id
        
        # Read
        retrieved_doc = db.query(Document).filter(Document.id == doc_id).first()
        assert retrieved_doc.title == "Test Manual"
        assert retrieved_doc.source == "test.pdf"
        
        # Update
        retrieved_doc.title = "Updated Manual"
        db.commit()
        
        updated_doc = db.query(Document).filter(Document.id == doc_id).first()
        assert updated_doc.title == "Updated Manual"
        
        # Delete
        db.delete(updated_doc)
        db.commit()
        
        deleted_doc = db.query(Document).filter(Document.id == doc_id).first()
        assert deleted_doc is None
        
        db.close()
        
    def test_vehicle_data_tables(self):
        """Test vehicle data tables exist and can be queried"""
        db = TestingSessionLocal()
        
        # Test VehicleSpec
        spec = VehicleSpec(
            model="Tesla Model Y",
            year=2022,
            range_miles=330,
            acceleration_0_60=4.8
        )
        db.add(spec)
        db.commit()
        
        retrieved_spec = db.query(VehicleSpec).filter(VehicleSpec.model == "Tesla Model Y").first()
        assert retrieved_spec.range_miles == 330
        
        db.delete(retrieved_spec)
        db.commit()
        db.close()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])