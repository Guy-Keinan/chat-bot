"""
V2 Configuration - Multi-Provider Support
Supports Google Gemini, OpenAI, and Anthropic with flexible switching
"""
from pydantic_settings import BaseSettings
from typing import List, Literal
import os


class Settings(BaseSettings):
    """Application settings with multi-provider support."""
    
    # === App Settings ===
    app_name: str = "RAG Chatbot V2"
    debug: bool = True
    host: str = "0.0.0.0"
    port: int = 8000
    
    # === LLM Provider Selection ===
    llm_provider: Literal["google", "openai", "anthropic"] = "google"
    llm_model: str = "gemini-pro"
    
    # === API Keys ===
    google_api_key: str = ""
    openai_api_key: str = ""
    anthropic_api_key: str = ""
    
    # === Embeddings (can be different from LLM) ===
    embeddings_provider: Literal["google", "openai"] = "google"
    embeddings_model: str = "models/embedding-001"
    
    # === Vector Store ===
    vector_store: str = "chroma"
    chroma_dir: str = "./data/chroma"
    
    # === Database ===
    database_url: str = "sqlite:///./data/chatbot.db"
    
    # === Security & Limits ===
    sql_allowed_tables: str = "vehicle_specs,tire_specs,charging_specs,maintenance_schedule,warranty_info"
    sql_timeout: int = 8
    agent_timeout: int = 12
    
    # === Tracing (Optional) ===
    langchain_tracing_v2: bool = False
    langchain_api_key: str = ""
    langchain_project: str = "chat-bot-v2"
    
    # === CORS ===
    cors_origins_str: str = "http://localhost:5173,http://localhost:3000"
    
    # === RAG Settings ===
    chunk_size: int = 500
    chunk_overlap: int = 50
    top_k: int = 4
    
    class Config:
        env_file = ".env"
        extra = "ignore"
    
    @property
    def cors_origins(self) -> List[str]:
        """Parse CORS origins from comma-separated string."""
        return [origin.strip() for origin in self.cors_origins_str.split(",")]
    
    @property
    def allowed_tables(self) -> List[str]:
        """Parse allowed SQL tables from comma-separated string."""
        return [table.strip() for table in self.sql_allowed_tables.split(",")]
    
    def get_llm_config(self) -> dict:
        """Get LLM configuration based on selected provider."""
        if self.llm_provider == "google":
            return {
                "provider": "google",
                "model": self.llm_model,
                "api_key": self.google_api_key
            }
        elif self.llm_provider == "openai":
            return {
                "provider": "openai", 
                "model": self.llm_model,
                "api_key": self.openai_api_key
            }
        elif self.llm_provider == "anthropic":
            return {
                "provider": "anthropic",
                "model": self.llm_model,
                "api_key": self.anthropic_api_key
            }
        else:
            raise ValueError(f"Unsupported LLM provider: {self.llm_provider}")
    
    def get_embeddings_config(self) -> dict:
        """Get embeddings configuration based on selected provider."""
        if self.embeddings_provider == "google":
            return {
                "provider": "google",
                "model": self.embeddings_model,
                "api_key": self.google_api_key
            }
        elif self.embeddings_provider == "openai":
            return {
                "provider": "openai",
                "model": self.embeddings_model,
                "api_key": self.openai_api_key
            }
        else:
            raise ValueError(f"Unsupported embeddings provider: {self.embeddings_provider}")
    
    def validate_config(self) -> bool:
        """Validate that required API keys are set."""
        if self.llm_provider == "google" and not self.google_api_key:
            raise ValueError("Google API key is required when LLM_PROVIDER=google")
        elif self.llm_provider == "openai" and not self.openai_api_key:
            raise ValueError("OpenAI API key is required when LLM_PROVIDER=openai")
        elif self.llm_provider == "anthropic" and not self.anthropic_api_key:
            raise ValueError("Anthropic API key is required when LLM_PROVIDER=anthropic")
        
        if self.embeddings_provider == "google" and not self.google_api_key:
            raise ValueError("Google API key is required when EMBEDDINGS_PROVIDER=google")
        elif self.embeddings_provider == "openai" and not self.openai_api_key:
            raise ValueError("OpenAI API key is required when EMBEDDINGS_PROVIDER=openai")
        
        return True


# Global settings instance
settings = Settings()

# Validate configuration on import
try:
    settings.validate_config()
except ValueError as e:
    print(f"⚠️  Configuration Error: {e}")
    print("💡 Please check your .env file and API keys")