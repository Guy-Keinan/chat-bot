"""
Comprehensive tests for database models
Tests Document, Chunk, ChatSession, Message, and Vehicle data models
"""
import pytest
from datetime import datetime
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base
from app.models.database import Document, Chunk, ChatSession, Message
from app.models.vehicle_data import VehicleSpec, TireSpec, ChargingSpec, MaintenanceSchedule, WarrantyInfo


# Test database setup
SQLALCHEMY_DATABASE_URL = "sqlite:///./test_models.db"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class TestDocumentModel:
    """Test Document model"""
    
    def setup_method(self):
        """Setup for each test"""
        Base.metadata.create_all(bind=engine)
        self.db = TestingSessionLocal()
        
    def teardown_method(self):
        """Cleanup after each test"""
        self.db.query(Document).delete()
        self.db.commit()
        self.db.close()
        
    def test_create_document(self):
        """Test creating a document"""
        doc = Document(
            title="Test Manual",
            source="test.pdf",
            hash="abc123",
        )
        self.db.add(doc)
        self.db.commit()
        
        assert doc.id is not None
        assert doc.title == "Test Manual"
        assert doc.source == "test.pdf"
        assert doc.hash == "abc123"
        assert doc.created_at is not None
        
    def test_document_unique_hash(self):
        """Test document hash uniqueness"""
        doc1 = Document(title="Doc1", source="doc1.pdf", hash="same_hash")
        self.db.add(doc1)
        self.db.commit()
        
        doc2 = Document(title="Doc2", source="doc2.pdf", hash="same_hash")
        self.db.add(doc2)
        
        with pytest.raises(Exception):  # Should raise IntegrityError
            self.db.commit()
            
    def test_document_relationships(self):
        """Test document-chunk relationship"""
        doc = Document(title="Test", source="test.pdf", hash="hash1")
        self.db.add(doc)
        self.db.commit()
        
        chunk1 = Chunk(document_id=doc.id, text="Chunk 1", tokens=10, page=1)
        chunk2 = Chunk(document_id=doc.id, text="Chunk 2", tokens=15, page=2)
        self.db.add_all([chunk1, chunk2])
        self.db.commit()
        
        retrieved_doc = self.db.query(Document).filter(Document.id == doc.id).first()
        assert len(retrieved_doc.chunks) == 2
        assert retrieved_doc.chunks[0].text == "Chunk 1"
        
    def test_document_cascade_delete(self):
        """Test cascade delete of chunks when document is deleted"""
        doc = Document(title="Test", source="test.pdf", hash="hash2")
        self.db.add(doc)
        self.db.commit()
        
        chunk = Chunk(document_id=doc.id, text="Chunk", tokens=10, page=1)
        self.db.add(chunk)
        self.db.commit()
        
        chunk_id = chunk.id
        
        # Delete document
        self.db.delete(doc)
        self.db.commit()
        
        # Chunk should also be deleted
        deleted_chunk = self.db.query(Chunk).filter(Chunk.id == chunk_id).first()
        assert deleted_chunk is None


class TestChunkModel:
    """Test Chunk model"""
    
    def setup_method(self):
        """Setup for each test"""
        Base.metadata.create_all(bind=engine)
        self.db = TestingSessionLocal()
        
        # Create a document for chunks
        self.doc = Document(title="Test", source="test.pdf", hash="chunk_test_hash")
        self.db.add(self.doc)
        self.db.commit()
        
    def teardown_method(self):
        """Cleanup after each test"""
        self.db.query(Chunk).delete()
        self.db.query(Document).delete()
        self.db.commit()
        self.db.close()
        
    def test_create_chunk(self):
        """Test creating a chunk"""
        chunk = Chunk(
            document_id=self.doc.id,
            text="This is a test chunk",
            tokens=5,
            page=1
        )
        self.db.add(chunk)
        self.db.commit()
        
        assert chunk.id is not None
        assert chunk.document_id == self.doc.id
        assert chunk.text == "This is a test chunk"
        assert chunk.tokens == 5
        assert chunk.page == 1
        assert chunk.created_at is not None
        
    def test_chunk_with_metadata(self):
        """Test chunk with metadata"""
        import json
        metadata = {"type": "header", "confidence": 0.95}
        
        chunk = Chunk(
            document_id=self.doc.id,
            text="Header text",
            tokens=2,
            page=1,
            metadata_json=json.dumps(metadata)
        )
        self.db.add(chunk)
        self.db.commit()
        
        retrieved_chunk = self.db.query(Chunk).filter(Chunk.id == chunk.id).first()
        retrieved_metadata = json.loads(retrieved_chunk.metadata_json)
        
        assert retrieved_metadata["type"] == "header"
        assert retrieved_metadata["confidence"] == 0.95
        
    def test_chunk_with_embedding(self):
        """Test chunk with embedding"""
        import pickle
        embedding = [0.1, 0.2, 0.3, 0.4, 0.5]
        embedding_bytes = pickle.dumps(embedding)
        
        chunk = Chunk(
            document_id=self.doc.id,
            text="Text with embedding",
            tokens=3,
            page=1,
            embedding=embedding_bytes
        )
        self.db.add(chunk)
        self.db.commit()
        
        retrieved_chunk = self.db.query(Chunk).filter(Chunk.id == chunk.id).first()
        retrieved_embedding = pickle.loads(retrieved_chunk.embedding)
        
        assert retrieved_embedding == embedding


class TestChatSessionModel:
    """Test ChatSession model"""
    
    def setup_method(self):
        """Setup for each test"""
        Base.metadata.create_all(bind=engine)
        self.db = TestingSessionLocal()
        
    def teardown_method(self):
        """Cleanup after each test"""
        self.db.query(ChatSession).delete()
        self.db.commit()
        self.db.close()
        
    def test_create_chat_session(self):
        """Test creating a chat session"""
        session = ChatSession(user_id="user123")
        self.db.add(session)
        self.db.commit()
        
        assert session.id is not None
        assert session.user_id == "user123"
        assert session.created_at is not None
        
    def test_chat_session_relationships(self):
        """Test chat session-message relationship"""
        session = ChatSession(user_id="user456")
        self.db.add(session)
        self.db.commit()
        
        msg1 = Message(session_id=session.id, role="user", content="Hello")
        msg2 = Message(session_id=session.id, role="assistant", content="Hi there")
        self.db.add_all([msg1, msg2])
        self.db.commit()
        
        retrieved_session = self.db.query(ChatSession).filter(ChatSession.id == session.id).first()
        assert len(retrieved_session.messages) == 2
        assert retrieved_session.messages[0].role == "user"
        assert retrieved_session.messages[1].role == "assistant"
        
    def test_chat_session_cascade_delete(self):
        """Test cascade delete of messages when session is deleted"""
        session = ChatSession(user_id="user789")
        self.db.add(session)
        self.db.commit()
        
        msg = Message(session_id=session.id, role="user", content="Test")
        self.db.add(msg)
        self.db.commit()
        
        msg_id = msg.id
        
        # Delete session
        self.db.delete(session)
        self.db.commit()
        
        # Message should also be deleted
        deleted_msg = self.db.query(Message).filter(Message.id == msg_id).first()
        assert deleted_msg is None


class TestMessageModel:
    """Test Message model"""
    
    def setup_method(self):
        """Setup for each test"""
        Base.metadata.create_all(bind=engine)
        self.db = TestingSessionLocal()
        
        # Create a session for messages
        self.session = ChatSession(user_id="test_user")
        self.db.add(self.session)
        self.db.commit()
        
    def teardown_method(self):
        """Cleanup after each test"""
        self.db.query(Message).delete()
        self.db.query(ChatSession).delete()
        self.db.commit()
        self.db.close()
        
    def test_create_message(self):
        """Test creating a message"""
        msg = Message(
            session_id=self.session.id,
            role="user",
            content="How do I charge my Tesla?"
        )
        self.db.add(msg)
        self.db.commit()
        
        assert msg.id is not None
        assert msg.session_id == self.session.id
        assert msg.role == "user"
        assert msg.content == "How do I charge my Tesla?"
        assert msg.created_at is not None
        
    def test_message_with_tool_calls(self):
        """Test message with tool calls"""
        import json
        tool_calls = {
            "tool": "search_documents",
            "query": "Tesla charging",
            "results": ["result1", "result2"]
        }
        
        msg = Message(
            session_id=self.session.id,
            role="assistant",
            content="Based on the documents...",
            tool_calls_json=json.dumps(tool_calls)
        )
        self.db.add(msg)
        self.db.commit()
        
        retrieved_msg = self.db.query(Message).filter(Message.id == msg.id).first()
        retrieved_tool_calls = json.loads(retrieved_msg.tool_calls_json)
        
        assert retrieved_tool_calls["tool"] == "search_documents"
        assert retrieved_tool_calls["query"] == "Tesla charging"


class TestVehicleSpecModel:
    """Test VehicleSpec model"""
    
    def setup_method(self):
        """Setup for each test"""
        Base.metadata.create_all(bind=engine)
        self.db = TestingSessionLocal()
        
    def teardown_method(self):
        """Cleanup after each test"""
        self.db.query(VehicleSpec).delete()
        self.db.commit()
        self.db.close()
        
    def test_create_vehicle_spec(self):
        """Test creating a vehicle spec"""
        spec = VehicleSpec(
            model="Tesla Model Y",
            year=2022,
            curb_weight_kg=2000,
            battery_capacity_kwh=75,
            range_km=530,
            range_miles=330
        )
        self.db.add(spec)
        self.db.commit()
        
        assert spec.id is not None
        assert spec.model == "Tesla Model Y"
        assert spec.year == 2022
        assert spec.battery_capacity_kwh == 75
        assert spec.range_miles == 330
        
    def test_query_vehicle_by_model(self):
        """Test querying vehicle by model"""
        spec1 = VehicleSpec(model="Tesla Model Y", year=2022, range_miles=330)
        spec2 = VehicleSpec(model="Tesla Model 3", year=2022, range_miles=350)
        self.db.add_all([spec1, spec2])
        self.db.commit()
        
        model_y = self.db.query(VehicleSpec).filter(VehicleSpec.model.like("%Model Y%")).first()
        assert model_y.model == "Tesla Model Y"
        assert model_y.range_miles == 330


class TestTireSpecModel:
    """Test TireSpec model"""
    
    def setup_method(self):
        """Setup for each test"""
        Base.metadata.create_all(bind=engine)
        self.db = TestingSessionLocal()
        
    def teardown_method(self):
        """Cleanup after each test"""
        self.db.query(TireSpec).delete()
        self.db.commit()
        self.db.close()
        
    def test_create_tire_spec(self):
        """Test creating a tire spec"""
        tire = TireSpec(
            model="Tesla Model Y",
            tire_size="255/45R19",
            recommended_pressure_front_psi=42,
            recommended_pressure_rear_psi=42,
            position="all"
        )
        self.db.add(tire)
        self.db.commit()
        
        assert tire.id is not None
        assert tire.model == "Tesla Model Y"
        assert tire.tire_size == "255/45R19"
        assert tire.recommended_pressure_front_psi == 42


class TestChargingSpecModel:
    """Test ChargingSpec model"""
    
    def setup_method(self):
        """Setup for each test"""
        Base.metadata.create_all(bind=engine)
        self.db = TestingSessionLocal()
        
    def teardown_method(self):
        """Cleanup after each test"""
        self.db.query(ChargingSpec).delete()
        self.db.commit()
        self.db.close()
        
    def test_create_charging_spec(self):
        """Test creating a charging spec"""
        charging = ChargingSpec(
            model="Tesla Model Y",
            charging_type="Supercharger",
            connector_type="CCS",
            max_power_kw=250,
            charging_time_0_80_minutes=27
        )
        self.db.add(charging)
        self.db.commit()
        
        assert charging.id is not None
        assert charging.model == "Tesla Model Y"
        assert charging.charging_type == "Supercharger"
        assert charging.max_power_kw == 250


class TestMaintenanceScheduleModel:
    """Test MaintenanceSchedule model"""
    
    def setup_method(self):
        """Setup for each test"""
        Base.metadata.create_all(bind=engine)
        self.db = TestingSessionLocal()
        
    def teardown_method(self):
        """Cleanup after each test"""
        self.db.query(MaintenanceSchedule).delete()
        self.db.commit()
        self.db.close()
        
    def test_create_maintenance_schedule(self):
        """Test creating a maintenance schedule"""
        maintenance = MaintenanceSchedule(
            model="Tesla Model Y",
            service_type="Tire Rotation",
            description="Rotate tires for even wear",
            interval_km=10000,
            interval_months=6
        )
        self.db.add(maintenance)
        self.db.commit()
        
        assert maintenance.id is not None
        assert maintenance.model == "Tesla Model Y"
        assert maintenance.service_type == "Tire Rotation"
        assert maintenance.interval_km == 10000


class TestWarrantyInfoModel:
    """Test WarrantyInfo model"""
    
    def setup_method(self):
        """Setup for each test"""
        Base.metadata.create_all(bind=engine)
        self.db = TestingSessionLocal()
        
    def teardown_method(self):
        """Cleanup after each test"""
        self.db.query(WarrantyInfo).delete()
        self.db.commit()
        self.db.close()
        
    def test_create_warranty_info(self):
        """Test creating warranty info"""
        warranty = WarrantyInfo(
            model="Tesla Model Y",
            component="Battery",
            duration_years=8,
            duration_miles=120000,
            coverage_details="Battery pack and drive unit coverage"
        )
        self.db.add(warranty)
        self.db.commit()
        
        assert warranty.id is not None
        assert warranty.model == "Tesla Model Y"
        assert warranty.component == "Battery"
        assert warranty.duration_years == 8
        assert warranty.duration_miles == 120000


class TestModelIntegration:
    """Integration tests for models"""
    
    def setup_method(self):
        """Setup for each test"""
        Base.metadata.create_all(bind=engine)
        self.db = TestingSessionLocal()
        
    def teardown_method(self):
        """Cleanup after each test"""
        self.db.query(Chunk).delete()
        self.db.query(Document).delete()
        self.db.query(Message).delete()
        self.db.query(ChatSession).delete()
        self.db.query(VehicleSpec).delete()
        self.db.query(TireSpec).delete()
        self.db.query(ChargingSpec).delete()
        self.db.query(MaintenanceSchedule).delete()
        self.db.query(WarrantyInfo).delete()
        self.db.commit()
        self.db.close()
        
    def test_complete_document_workflow(self):
        """Test complete document workflow"""
        # Create document
        doc = Document(title="Complete Test", source="complete.pdf", hash="complete_hash")
        self.db.add(doc)
        self.db.commit()
        
        # Add chunks
        chunks = [
            Chunk(document_id=doc.id, text=f"Chunk {i}", tokens=10, page=i)
            for i in range(1, 6)
        ]
        self.db.add_all(chunks)
        self.db.commit()
        
        # Query document with chunks
        retrieved_doc = self.db.query(Document).filter(Document.id == doc.id).first()
        assert len(retrieved_doc.chunks) == 5
        
        # Query chunks by page
        page_3_chunk = self.db.query(Chunk).filter(
            Chunk.document_id == doc.id,
            Chunk.page == 3
        ).first()
        assert page_3_chunk.text == "Chunk 3"
        
    def test_complete_chat_workflow(self):
        """Test complete chat workflow"""
        # Create session
        session = ChatSession(user_id="workflow_user")
        self.db.add(session)
        self.db.commit()
        
        # Add conversation
        messages = [
            Message(session_id=session.id, role="user", content="Hello"),
            Message(session_id=session.id, role="assistant", content="Hi!"),
            Message(session_id=session.id, role="user", content="How are you?"),
            Message(session_id=session.id, role="assistant", content="I'm good!")
        ]
        self.db.add_all(messages)
        self.db.commit()
        
        # Query conversation
        conversation = self.db.query(Message).filter(
            Message.session_id == session.id
        ).order_by(Message.created_at).all()
        
        assert len(conversation) == 4
        assert conversation[0].content == "Hello"
        assert conversation[-1].content == "I'm good!"
        
    def test_complete_vehicle_data_workflow(self):
        """Test complete vehicle data workflow"""
        model_name = "Tesla Model Y"
        
        # Add all vehicle data
        spec = VehicleSpec(model=model_name, year=2022, range_miles=330)
        tire = TireSpec(model=model_name, tire_size="255/45R19", recommended_pressure_front_psi=42)
        charging = ChargingSpec(model=model_name, charging_type="Supercharger", max_power_kw=250)
        maintenance = MaintenanceSchedule(model=model_name, service_type="Tire Rotation", interval_km=10000)
        warranty = WarrantyInfo(model=model_name, component="Battery", duration_years=8)
        
        self.db.add_all([spec, tire, charging, maintenance, warranty])
        self.db.commit()
        
        # Query all data for model
        specs = self.db.query(VehicleSpec).filter(VehicleSpec.model.like(f"%{model_name}%")).all()
        tires = self.db.query(TireSpec).filter(TireSpec.model.like(f"%{model_name}%")).all()
        chargers = self.db.query(ChargingSpec).filter(ChargingSpec.model.like(f"%{model_name}%")).all()
        schedules = self.db.query(MaintenanceSchedule).filter(MaintenanceSchedule.model.like(f"%{model_name}%")).all()
        warranties = self.db.query(WarrantyInfo).filter(WarrantyInfo.model.like(f"%{model_name}%")).all()
        
        assert len(specs) == 1
        assert len(tires) == 1
        assert len(chargers) == 1
        assert len(schedules) == 1
        assert len(warranties) == 1


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
