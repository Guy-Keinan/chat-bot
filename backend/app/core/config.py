"""
Application configuration settings.
"""
from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    """Application settings."""
    
    # App
    app_name: str = "RAG Chatbot API"
    debug: bool = True
    host: str = "0.0.0.0"
    port: int = 8000
    
    # Database
    database_url: str = "sqlite:///./chatbot.db"
    
    # CORS - as string with comma separation
    cors_origins_str: str = "http://localhost:5173,http://localhost:3000"
    
    # Embeddings
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    chunk_size: int = 300  # Reduced from 500 for faster LLM processing
    chunk_overlap: int = 30  # Reduced from 50 to minimize duplicates
    
    # LLM
    llm_model: str = "llama3.2:1b"  # Fast 1B parameter model
    
    class Config:
        env_file = ".env"
        extra = "ignore"  # Ignore extra fields from env
    
    @property
    def cors_origins(self) -> List[str]:
        """Parse CORS origins from comma-separated string."""
        return [origin.strip() for origin in self.cors_origins_str.split(",")]


settings = Settings()

