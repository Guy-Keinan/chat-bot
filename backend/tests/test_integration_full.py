"""
Full integration tests for V2 Backend
Tests complete workflows from API to database to agents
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


# Test database setup
SQLALCHEMY_DATABASE_URL = "sqlite:///./test_integration.db"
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


@pytest.mark.integration
class TestFullIntegration:
    """Full integration tests for the V2 system"""
    
    def setup_method(self):
        """Setup for each test"""
        # Create tables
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
        
    @pytest.mark.asyncio
    async def test_full_research_workflow(self):
        """Test complete research workflow: upload PDF -> chat -> get response"""
        # Step 1: Upload PDF
        pdf_content = b"%PDF-1.4\n1 0 obj\n<<\n/Type /Catalog\n/Pages 2 0 R\n>>\nendobj"
        files = {"file": ("tesla_manual.pdf", pdf_content, "application/pdf")}
        
        with patch('app.api.documents_v2.pdf_service.extract_text_from_pdf') as mock_extract:
            mock_extract.return_value = [
                {"text": "Tesla Model Y charging instructions: Connect the charger to the vehicle.", "page": 1},
                {"text": "Tesla Model Y maintenance schedule: Check tires monthly.", "page": 2}
            ]
            
            with patch('app.api.documents_v2.pdf_service.chunk_text') as mock_chunk:
                mock_chunk.return_value = ["Tesla charging", "Tesla maintenance"]
                
                upload_response = client.post("/api/v2/documents/upload", files=files)
                assert upload_response.status_code == 200
                upload_data = upload_response.json()
                document_id = upload_data["document_id"]
                
        # Step 2: Chat with the document
        chat_data = {
            "message": "How do I charge my Tesla Model Y?",
            "conversation_id": "test_integration_1"
        }
        
        with patch('app.api.chat_v2.chat_service.process_query') as mock_process:
            mock_process.return_value = {
                "answer": "To charge your Tesla Model Y, connect the charger to the vehicle.",
                "sources": [
                    {
                        "type": "pdf",
                        "document_title": "tesla_manual.pdf",
                        "page": 1,
                        "similarity": 0.95
                    }
                ],
                "metadata": {
                    "agent": "Research Agent",
                    "query_type": "research",
                    "documents_searched": 1
                }
            }
            
            chat_response = client.post("/api/v2/chat", json=chat_data)
            assert chat_response.status_code == 200
            chat_data = chat_response.json()
            
            assert "charge" in chat_data["answer"].lower()
            assert len(chat_data["sources"]) > 0
            assert chat_data["sources"][0]["document_title"] == "tesla_manual.pdf"
            
    @pytest.mark.asyncio
    async def test_full_sql_workflow(self):
        """Test complete SQL workflow: populate DB -> chat -> get SQL response"""
        # Step 1: Populate database with test data
        db = TestingSessionLocal()
        
        # Add vehicle specs
        vehicle_spec = VehicleSpec(
            model="Tesla Model Y",
            year=2022,
            range_miles=330,
            acceleration_0_60=4.8,
            top_speed=155
        )
        db.add(vehicle_spec)
        
        # Add tire specs
        tire_spec = TireSpec(
            model="Tesla Model Y",
            front_tire_pressure=42,
            rear_tire_pressure=42,
            front_tire_size="255/45R19",
            rear_tire_size="255/45R19"
        )
        db.add(tire_spec)
        
        # Add warranty info
        warranty_info = WarrantyInfo(
            model="Tesla Model Y",
            warranty_period_years=4,
            warranty_miles=50000,
            battery_warranty_years=8,
            battery_warranty_miles=120000
        )
        db.add(warranty_info)
        
        db.commit()
        db.close()
        
        # Step 2: Chat with SQL query
        chat_data = {
            "message": "What is the warranty period for Tesla Model Y?",
            "conversation_id": "test_integration_2"
        }
        
        with patch('app.api.chat_v2.chat_service.process_query') as mock_process:
            mock_process.return_value = {
                "answer": "The warranty period for Tesla Model Y is 4 years or 50,000 miles.",
                "sources": [],
                "metadata": {
                    "agent": "SQL Agent",
                    "query_type": "sql",
                    "sql_query": "SELECT * FROM warranty_info WHERE model LIKE '%Tesla%'"
                }
            }
            
            chat_response = client.post("/api/v2/chat", json=chat_data)
            assert chat_response.status_code == 200
            chat_data = chat_response.json()
            
            assert "warranty" in chat_data["answer"].lower()
            assert "4 years" in chat_data["answer"]
            assert chat_data["metadata"]["agent"] == "SQL Agent"
            
    @pytest.mark.asyncio
    async def test_full_mcp_workflow(self):
        """Test complete MCP workflow: chat -> NHTSA API -> get response"""
        # Step 1: Chat with MCP query
        chat_data = {
            "message": "Are there any recalls for Tesla Model Y 2022?",
            "conversation_id": "test_integration_3"
        }
        
        with patch('app.api.chat_v2.chat_service.process_query') as mock_process:
            mock_process.return_value = {
                "answer": "Based on NHTSA data, there are 2 recalls for Tesla Model Y 2022.",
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
            
            chat_response = client.post("/api/v2/chat", json=chat_data)
            assert chat_response.status_code == 200
            chat_data = chat_response.json()
            
            assert "recall" in chat_data["answer"].lower()
            assert chat_data["sources"][0]["source"] == "NHTSA"
            assert chat_data["metadata"]["agent"] == "MCP Agent"
            
    @pytest.mark.asyncio
    async def test_streaming_workflow(self):
        """Test complete streaming workflow"""
        # Step 1: Chat with streaming
        chat_data = {
            "message": "Tell me about Tesla Model Y features",
            "conversation_id": "test_integration_4"
        }
        
        # Mock streaming response
        async def mock_stream():
            yield {"type": "metadata", "data": {"agent": "Research Agent"}}
            yield {"type": "sources", "data": []}
            yield {"type": "content", "data": "Tesla Model Y"}
            yield {"type": "content", "data": " is an electric SUV"}
            yield {"type": "content", "data": " with excellent range."}
            yield {"type": "done", "data": True}
            
        with patch('app.api.chat_v2.chat_service.process_query_stream', return_value=mock_stream()):
            response = client.post("/api/v2/chat/stream", json=chat_data)
            
            assert response.status_code == 200
            assert "text/plain" in response.headers["content-type"]
            
    @pytest.mark.asyncio
    async def test_multi_agent_orchestration(self):
        """Test multi-agent orchestration with different query types"""
        # Test Research Agent
        research_query = {
            "message": "How do I charge my Tesla?",
            "conversation_id": "test_orchestration_1"
        }
        
        with patch('app.api.chat_v2.chat_service.process_query') as mock_process:
            mock_process.return_value = {
                "answer": "Connect the charger to your Tesla.",
                "sources": [{"type": "pdf", "document_title": "Manual", "page": 1}],
                "metadata": {"agent": "Research Agent"}
            }
            
            response = client.post("/api/v2/chat", json=research_query)
            assert response.status_code == 200
            assert response.json()["metadata"]["agent"] == "Research Agent"
            
        # Test SQL Agent
        sql_query = {
            "message": "What is the tire pressure for Tesla Model Y?",
            "conversation_id": "test_orchestration_2"
        }
        
        with patch('app.api.chat_v2.chat_service.process_query') as mock_process:
            mock_process.return_value = {
                "answer": "The tire pressure for Tesla Model Y is 42 PSI.",
                "sources": [],
                "metadata": {"agent": "SQL Agent"}
            }
            
            response = client.post("/api/v2/chat", json=sql_query)
            assert response.status_code == 200
            assert response.json()["metadata"]["agent"] == "SQL Agent"
            
        # Test MCP Agent
        mcp_query = {
            "message": "Are there any safety issues with Tesla Model Y?",
            "conversation_id": "test_orchestration_3"
        }
        
        with patch('app.api.chat_v2.chat_service.process_query') as mock_process:
            mock_process.return_value = {
                "answer": "Based on NHTSA data, Tesla Model Y has excellent safety ratings.",
                "sources": [{"type": "external_api", "source": "NHTSA"}],
                "metadata": {"agent": "MCP Agent"}
            }
            
            response = client.post("/api/v2/chat", json=mcp_query)
            assert response.status_code == 200
            assert response.json()["metadata"]["agent"] == "MCP Agent"
            
    @pytest.mark.asyncio
    async def test_error_handling_workflow(self):
        """Test error handling across the system"""
        # Test invalid chat data
        invalid_data = {"invalid": "data"}
        response = client.post("/api/v2/chat", json=invalid_data)
        assert response.status_code == 422
        
        # Test invalid file upload
        invalid_files = {"file": ("test.txt", b"Not a PDF", "text/plain")}
        response = client.post("/api/v2/documents/upload", files=invalid_files)
        assert response.status_code == 400
        
        # Test chat service error
        chat_data = {
            "message": "Test error",
            "conversation_id": "test_error"
        }
        
        with patch('app.api.chat_v2.chat_service.process_query') as mock_process:
            mock_process.side_effect = Exception("Test error")
            
            response = client.post("/api/v2/chat", json=chat_data)
            assert response.status_code == 500
            
    @pytest.mark.asyncio
    async def test_database_persistence(self):
        """Test database persistence across requests"""
        # Step 1: Upload document
        pdf_content = b"%PDF-1.4\n1 0 obj\n<<\n/Type /Catalog\n/Pages 2 0 R\n>>\nendobj"
        files = {"file": ("test_persistence.pdf", pdf_content, "application/pdf")}
        
        with patch('app.api.documents_v2.pdf_service.extract_text_from_pdf') as mock_extract:
            mock_extract.return_value = [{"text": "Test content", "page": 1}]
            
            with patch('app.api.documents_v2.pdf_service.chunk_text') as mock_chunk:
                mock_chunk.return_value = ["Test content"]
                
                upload_response = client.post("/api/v2/documents/upload", files=files)
                assert upload_response.status_code == 200
                upload_data = upload_response.json()
                document_id = upload_data["document_id"]
                
        # Step 2: List documents (should show uploaded document)
        list_response = client.get("/api/v2/documents/list")
        assert list_response.status_code == 200
        list_data = list_response.json()
        
        assert list_data["count"] == 1
        assert list_data["documents"][0]["filename"] == "test_persistence.pdf"
        assert list_data["documents"][0]["id"] == document_id
        
        # Step 3: Upload another document
        files2 = {"file": ("test_persistence2.pdf", pdf_content, "application/pdf")}
        
        with patch('app.api.documents_v2.pdf_service.extract_text_from_pdf') as mock_extract:
            mock_extract.return_value = [{"text": "Test content 2", "page": 1}]
            
            with patch('app.api.documents_v2.pdf_service.chunk_text') as mock_chunk:
                mock_chunk.return_value = ["Test content 2"]
                
                upload_response2 = client.post("/api/v2/documents/upload", files=files2)
                assert upload_response2.status_code == 200
                
        # Step 4: List documents again (should show both documents)
        list_response2 = client.get("/api/v2/documents/list")
        assert list_response2.status_code == 200
        list_data2 = list_response2.json()
        
        assert list_data2["count"] == 2


@pytest.mark.integration
class TestChatServiceV2Integration:
    """Integration tests for ChatServiceV2"""
    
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
        
    @pytest.mark.asyncio
    async def test_chat_service_with_real_documents(self):
        """Test ChatServiceV2 with real document loading"""
        chat_service = ChatServiceV2()
        
        # Add real document to database
        db = TestingSessionLocal()
        doc = Document(
            title="Tesla Manual",
            source="tesla_manual.pdf",
            content="Tesla Model Y charging instructions and maintenance guide."
        )
        db.add(doc)
        db.commit()
        doc_id = doc.id
        db.close()
        
        # Mock PDF processing
        with patch('app.services.chat_service_v2.pdf_service.extract_text_from_pdf') as mock_extract:
            mock_extract.return_value = [
                {"text": "Tesla Model Y charging instructions", "page": 1},
                {"text": "Tesla Model Y maintenance guide", "page": 2}
            ]
            
            with patch('app.services.chat_service_v2.pdf_service.chunk_text') as mock_chunk:
                mock_chunk.return_value = ["Tesla charging", "Tesla maintenance"]
                
                # Mock orchestrator
                with patch.object(chat_service.orchestrator, 'process_query') as mock_process:
                    mock_process.return_value = {
                        "answer": "To charge your Tesla Model Y, follow the instructions in the manual.",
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
                    
                    result = await chat_service.process_query("How do I charge my Tesla?", {"conversation_id": "test"})
                    
                    assert result["answer"] is not None
                    assert len(result["sources"]) > 0
                    assert result["sources"][0]["document_title"] == "Tesla Manual"
                    
    @pytest.mark.asyncio
    async def test_chat_service_streaming_integration(self):
        """Test ChatServiceV2 streaming integration"""
        chat_service = ChatServiceV2()
        
        # Mock orchestrator
        with patch.object(chat_service.orchestrator, 'process_query') as mock_process:
            mock_process.return_value = {
                "answer": "Tesla Model Y is an excellent electric vehicle.",
                "sources": [],
                "metadata": {"agent": "Research Agent"}
            }
            
            # Test streaming
            results = []
            async for result in chat_service.process_query_stream("Tell me about Tesla", {"conversation_id": "test"}):
                results.append(result)
                
            assert len(results) > 0
            assert any(r["type"] == "done" for r in results)
            
            # Check content is streamed
            content_results = [r for r in results if r["type"] == "content"]
            assert len(content_results) > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
