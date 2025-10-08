"""
Database models for documents, chunks, chat sessions, and messages.
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, LargeBinary
from sqlalchemy.orm import relationship
from datetime import datetime
from app.core.database import Base


class Document(Base):
    """Document table - stores metadata about uploaded PDFs."""
    __tablename__ = "documents"
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    source = Column(String(255), nullable=True)  # Original filename or URL
    uri = Column(String(500), nullable=True)  # Storage location
    hash = Column(String(64), unique=True, nullable=False)  # SHA256 for deduplication
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationship
    chunks = relationship("Chunk", back_populates="document", cascade="all, delete-orphan")


class Chunk(Base):
    """Chunk table - stores text chunks with embeddings."""
    __tablename__ = "chunks"
    
    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=False, index=True)
    text = Column(Text, nullable=False)
    tokens = Column(Integer, nullable=False)  # Token count
    page = Column(Integer, nullable=True)  # Page number in PDF
    metadata_json = Column(Text, nullable=True)  # Additional metadata as JSON
    embedding = Column(LargeBinary, nullable=True)  # Vector embedding stored as bytes
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationship
    document = relationship("Document", back_populates="chunks")


class ChatSession(Base):
    """Chat session table - tracks conversation sessions."""
    __tablename__ = "chat_sessions"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String(255), nullable=True)  # Optional user identifier
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationship
    messages = relationship("Message", back_populates="session", cascade="all, delete-orphan")


class Message(Base):
    """Message table - stores chat messages."""
    __tablename__ = "messages"
    
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("chat_sessions.id"), nullable=False, index=True)
    role = Column(String(50), nullable=False)  # 'user', 'assistant', 'system'
    content = Column(Text, nullable=False)
    tool_calls_json = Column(Text, nullable=True)  # Tool calls/results as JSON
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationship
    session = relationship("ChatSession", back_populates="messages")

