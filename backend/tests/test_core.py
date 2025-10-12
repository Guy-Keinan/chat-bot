"""
Comprehensive tests for core modules
Tests config and database functionality
"""
import pytest
import os
from unittest.mock import patch, Mock
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import Settings, settings
from app.core.database import get_db, Base, init_db


class TestSettings:
    """Test Settings configuration"""
    
    def test_settings_initialization(self):
        """Test settings initializes correctly"""
        test_settings = Settings()
        
        assert test_settings.database_url is not None
        assert test_settings.llm_provider is not None
        assert test_settings.llm_model is not None
        
    def test_get_llm_config_google(self):
        """Test LLM config for Google provider"""
        with patch.dict(os.environ, {
            "LLM_PROVIDER": "google",
            "GOOGLE_API_KEY": "test_key",
            "LLM_MODEL": "gemini-2.5-flash"
        }):
            test_settings = Settings()
            llm_config = test_settings.get_llm_config()
            
            assert llm_config["provider"] == "google"
            assert llm_config["api_key"] == "test_key"
            assert llm_config["model"] == "gemini-2.5-flash"
            assert llm_config["temperature"] == 0.1
            
    def test_get_llm_config_openai(self):
        """Test LLM config for OpenAI provider"""
        with patch.dict(os.environ, {
            "LLM_PROVIDER": "openai",
            "OPENAI_API_KEY": "test_openai_key",
            "LLM_MODEL": "gpt-4o-mini"
        }):
            test_settings = Settings()
            llm_config = test_settings.get_llm_config()
            
            assert llm_config["provider"] == "openai"
            assert llm_config["api_key"] == "test_openai_key"
            assert llm_config["model"] == "gpt-4o-mini"
            
    def test_get_embeddings_config_google(self):
        """Test embeddings config for Google provider"""
        with patch.dict(os.environ, {
            "EMBEDDINGS_PROVIDER": "google",
            "GOOGLE_API_KEY": "test_key",
            "EMBEDDINGS_MODEL": "text-embedding-004"
        }):
            test_settings = Settings()
            embeddings_config = test_settings.get_embeddings_config()
            
            assert embeddings_config["provider"] == "google"
            assert embeddings_config["api_key"] == "test_key"
            assert embeddings_config["model"] == "text-embedding-004"
            
    def test_get_embeddings_config_openai(self):
        """Test embeddings config for OpenAI provider"""
        with patch.dict(os.environ, {
            "EMBEDDINGS_PROVIDER": "openai",
            "OPENAI_API_KEY": "test_openai_key",
            "EMBEDDINGS_MODEL": "text-embedding-3-small"
        }):
            test_settings = Settings()
            embeddings_config = test_settings.get_embeddings_config()
            
            assert embeddings_config["provider"] == "openai"
            assert embeddings_config["api_key"] == "test_openai_key"
            assert embeddings_config["model"] == "text-embedding-3-small"
            
    def test_database_url(self):
        """Test database URL configuration"""
        with patch.dict(os.environ, {
            "DATABASE_URL": "sqlite:///./test.db"
        }):
            test_settings = Settings()
            
            assert test_settings.database_url == "sqlite:///./test.db"
            
    def test_debug_mode(self):
        """Test debug mode configuration"""
        with patch.dict(os.environ, {"DEBUG": "true"}):
            test_settings = Settings()
            assert test_settings.debug is True
            
        with patch.dict(os.environ, {"DEBUG": "false"}):
            test_settings = Settings()
            assert test_settings.debug is False
            
    def test_host_and_port(self):
        """Test host and port configuration"""
        with patch.dict(os.environ, {
            "HOST": "127.0.0.1",
            "PORT": "8080"
        }):
            test_settings = Settings()
            assert test_settings.host == "127.0.0.1"
            assert test_settings.port == 8080
            
    def test_global_settings_instance(self):
        """Test global settings instance"""
        assert settings is not None
        assert isinstance(settings, Settings)
        assert settings.llm_provider in ["google", "openai"]


class TestDatabase:
    """Test database functionality"""
    
    def test_base_declarative(self):
        """Test Base is correctly defined"""
        from app.core.database import Base
        
        assert Base is not None
        assert hasattr(Base, 'metadata')
        
    def test_get_db_generator(self):
        """Test get_db returns a generator"""
        db_gen = get_db()
        
        assert hasattr(db_gen, '__next__')
        
    def test_get_db_yields_session(self):
        """Test get_db yields a database session"""
        db_gen = get_db()
        db = next(db_gen)
        
        # Should be a database session
        assert hasattr(db, 'query')
        assert hasattr(db, 'commit')
        assert hasattr(db, 'rollback')
        
        # Cleanup
        try:
            next(db_gen)
        except StopIteration:
            pass
            
    def test_init_db_creates_tables(self):
        """Test init_db creates database tables"""
        # Create a test database
        test_engine = create_engine(
            "sqlite:///./test_init.db",
            connect_args={"check_same_thread": False}
        )
        
        # Initialize database
        init_db(test_engine)
        
        # Check that tables exist
        from app.models.database import Document, Chunk, ChatSession, Message
        from app.models.vehicle_data import VehicleSpec
        
        assert Base.metadata.tables.get('documents') is not None
        assert Base.metadata.tables.get('chunks') is not None
        assert Base.metadata.tables.get('chat_sessions') is not None
        assert Base.metadata.tables.get('messages') is not None
        assert Base.metadata.tables.get('vehicle_specs') is not None
        
        # Cleanup
        Base.metadata.drop_all(bind=test_engine)
        test_engine.dispose()
        
        # Remove test database file
        import os
        if os.path.exists("./test_init.db"):
            os.remove("./test_init.db")


class TestDatabaseIntegration:
    """Integration tests for database"""
    
    def setup_method(self):
        """Setup for each test"""
        self.test_engine = create_engine(
            "sqlite:///./test_integration.db",
            connect_args={"check_same_thread": False}
        )
        Base.metadata.create_all(bind=self.test_engine)
        self.TestingSessionLocal = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=self.test_engine
        )
        
    def teardown_method(self):
        """Cleanup after each test"""
        Base.metadata.drop_all(bind=self.test_engine)
        self.test_engine.dispose()
        
        import os
        if os.path.exists("./test_integration.db"):
            os.remove("./test_integration.db")
            
    def test_database_connection(self):
        """Test database connection"""
        db = self.TestingSessionLocal()
        
        # Should be able to execute a query
        result = db.execute("SELECT 1")
        assert result is not None
        
        db.close()
        
    def test_database_transaction(self):
        """Test database transaction"""
        from app.models.database import Document
        
        db = self.TestingSessionLocal()
        
        # Add document
        doc = Document(title="Test", source="test.pdf", hash="test_hash")
        db.add(doc)
        db.commit()
        
        # Retrieve document
        retrieved = db.query(Document).filter(Document.title == "Test").first()
        assert retrieved is not None
        assert retrieved.title == "Test"
        
        db.close()
        
    def test_database_rollback(self):
        """Test database rollback"""
        from app.models.database import Document
        
        db = self.TestingSessionLocal()
        
        # Add document but rollback
        doc = Document(title="Rollback Test", source="test.pdf", hash="rollback_hash")
        db.add(doc)
        db.rollback()
        
        # Document should not exist
        retrieved = db.query(Document).filter(Document.title == "Rollback Test").first()
        assert retrieved is None
        
        db.close()
        
    def test_database_multiple_sessions(self):
        """Test multiple database sessions"""
        from app.models.database import Document
        
        # Session 1: Create document
        db1 = self.TestingSessionLocal()
        doc = Document(title="Multi Session", source="test.pdf", hash="multi_hash")
        db1.add(doc)
        db1.commit()
        doc_id = doc.id
        db1.close()
        
        # Session 2: Retrieve document
        db2 = self.TestingSessionLocal()
        retrieved = db2.query(Document).filter(Document.id == doc_id).first()
        assert retrieved is not None
        assert retrieved.title == "Multi Session"
        db2.close()


class TestConfigIntegration:
    """Integration tests for configuration"""
    
    def test_config_with_env_variables(self):
        """Test configuration with environment variables"""
        with patch.dict(os.environ, {
            "LLM_PROVIDER": "google",
            "GOOGLE_API_KEY": "test_key_123",
            "LLM_MODEL": "gemini-2.5-flash",
            "EMBEDDINGS_PROVIDER": "google",
            "EMBEDDINGS_MODEL": "text-embedding-004",
            "DATABASE_URL": "sqlite:///./test_env.db",
            "DEBUG": "true",
            "HOST": "0.0.0.0",
            "PORT": "8000"
        }):
            test_settings = Settings()
            
            # Verify all settings
            assert test_settings.llm_provider == "google"
            assert test_settings.llm_model == "gemini-2.5-flash"
            assert test_settings.embeddings_provider == "google"
            assert test_settings.embeddings_model == "text-embedding-004"
            assert test_settings.database_url == "sqlite:///./test_env.db"
            assert test_settings.debug is True
            assert test_settings.host == "0.0.0.0"
            assert test_settings.port == 8000
            
            # Verify config methods
            llm_config = test_settings.get_llm_config()
            assert llm_config["provider"] == "google"
            assert llm_config["api_key"] == "test_key_123"
            assert llm_config["model"] == "gemini-2.5-flash"
            
            embeddings_config = test_settings.get_embeddings_config()
            assert embeddings_config["provider"] == "google"
            assert embeddings_config["model"] == "text-embedding-004"
            
    def test_config_defaults(self):
        """Test configuration with default values"""
        # Clear environment variables
        env_vars_to_clear = [
            "LLM_PROVIDER", "GOOGLE_API_KEY", "OPENAI_API_KEY",
            "LLM_MODEL", "EMBEDDINGS_PROVIDER", "EMBEDDINGS_MODEL",
            "DEBUG", "HOST", "PORT"
        ]
        
        with patch.dict(os.environ, {}, clear=True):
            # Set minimal required vars
            os.environ["DATABASE_URL"] = "sqlite:///./test.db"
            os.environ["LLM_PROVIDER"] = "google"
            os.environ["GOOGLE_API_KEY"] = "test_key"
            os.environ["EMBEDDINGS_PROVIDER"] = "google"
            
            test_settings = Settings()
            
            # Should have defaults
            assert test_settings.llm_model is not None
            assert test_settings.embeddings_model is not None
            
    def test_config_validation(self):
        """Test configuration validation"""
        with patch.dict(os.environ, {
            "LLM_PROVIDER": "google",
            "GOOGLE_API_KEY": "valid_key",
            "LLM_MODEL": "gemini-2.5-flash"
        }):
            test_settings = Settings()
            
            # Get LLM config should work
            llm_config = test_settings.get_llm_config()
            assert llm_config is not None
            assert "provider" in llm_config
            assert "api_key" in llm_config
            assert "model" in llm_config
            assert "temperature" in llm_config
            
    def test_provider_switching(self):
        """Test switching between providers"""
        # Test Google provider
        with patch.dict(os.environ, {
            "LLM_PROVIDER": "google",
            "GOOGLE_API_KEY": "google_key",
            "LLM_MODEL": "gemini-2.5-flash"
        }):
            test_settings = Settings()
            llm_config = test_settings.get_llm_config()
            assert llm_config["provider"] == "google"
            
        # Test OpenAI provider
        with patch.dict(os.environ, {
            "LLM_PROVIDER": "openai",
            "OPENAI_API_KEY": "openai_key",
            "LLM_MODEL": "gpt-4o-mini"
        }):
            test_settings = Settings()
            llm_config = test_settings.get_llm_config()
            assert llm_config["provider"] == "openai"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
