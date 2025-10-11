"""
Documents API V2 - Simplified PDF upload for Research Agent
Works without embeddings - uses simple text chunking
"""
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import Dict
import json

from app.core.database import get_db
from app.models.database import Document, Chunk
from app.services.pdf_service import PDFService
from app.services.chat_service_v2 import get_chat_service_v2


router = APIRouter(prefix="/api/v2/documents", tags=["documents-v2"])


@router.get("/")
async def list_documents(db: Session = Depends(get_db)) -> Dict:
    """
    List all uploaded documents.
    
    Returns:
        List of documents with metadata
    """
    documents = db.query(Document).all()
    
    return {
        "documents": [
            {
                "id": doc.id,
                "filename": doc.source,
                "title": doc.title,
                "uploaded_at": doc.created_at.isoformat() if doc.created_at else None,
                "chunk_count": len(doc.chunks) if doc.chunks else 0
            }
            for doc in documents
        ],
        "total": len(documents)
    }


@router.post("/upload")
async def upload_pdf(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
) -> Dict:
    """
    Upload and process a PDF file for V2 Research Agent.
    
    This version:
    1. Reads PDF content
    2. Extracts text from each page
    3. Chunks the text
    4. Stores in database (without embeddings)
    5. Loads into Research Agent's memory
    
    Note: No embeddings are generated - uses simple text search
    """
    # Validate file type
    if not file.filename.endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")
    
    # Read file content
    pdf_bytes = await file.read()
    
    # Get services
    pdf_service = PDFService()
    
    # Calculate hash for deduplication
    file_hash = pdf_service.calculate_hash(pdf_bytes)
    
    # Check if document already exists
    existing_doc = db.query(Document).filter(Document.hash == file_hash).first()
    if existing_doc:
        # Load into Research Agent anyway
        chat_service = get_chat_service_v2()
        chat_service._load_documents_to_research_agent(db, existing_doc.id)
        
        return {
            "message": "Document already exists and loaded into Research Agent",
            "document_id": existing_doc.id,
            "title": existing_doc.title,
            "chunks_count": len(existing_doc.chunks)
        }
    
    # Extract text from PDF with page information
    pdf_pages = pdf_service.extract_text_from_pdf(pdf_bytes, as_pages=True)
    
    if not pdf_pages:
        raise HTTPException(status_code=400, detail="Could not extract text from PDF")
    
    # Count pages from actual PDF
    page_count = len(pdf_pages)
    
    # Create document record
    document = Document(
        title=file.filename,
        source=file.filename,
        uri=f"uploads/{file.filename}",
        hash=file_hash
    )
    db.add(document)
    db.flush()  # Get document.id without committing
    
    # Process each page and create chunks with page numbers
    all_chunks = []
    for page_data in pdf_pages:
        page_num = page_data["page"]
        page_text = page_data["text"]
        
        # Chunk the page text
        chunks = pdf_service.chunk_text(page_text, chunk_size=1000, overlap=200)
        
        for i, chunk_text in enumerate(chunks):
            chunk = Chunk(
                document_id=document.id,
                text=chunk_text,
                tokens=len(chunk_text) // 4,  # Approximate token count
                page=page_num,  # Store actual page number
                metadata_json=json.dumps({
                    "chunk_index": i,
                    "page": page_num
                })
            )
            all_chunks.append(chunk)
    
    # Add all chunks to database
    db.add_all(all_chunks)
    db.commit()
    
    # Load document into Research Agent
    chat_service = get_chat_service_v2()
    chat_service._load_documents_to_research_agent(db, document.id)
    
    return {
        "message": "PDF uploaded, processed, and loaded into Research Agent",
        "document_id": document.id,
        "title": document.title,
        "page_count": page_count,
        "chunks_count": len(all_chunks),
        "loaded_in_research_agent": True
    }


@router.get("/list")
async def list_documents_simple(db: Session = Depends(get_db)) -> Dict:
    """List all uploaded documents."""
    documents = db.query(Document).all()
    
    return {
        "documents": [
            {
                "id": doc.id,
                "title": doc.title,
                "filename": doc.source,
                "uploaded_at": doc.created_at.isoformat() if doc.created_at else None,
                "chunks_count": len(doc.chunks) if doc.chunks else 0
            }
            for doc in documents
        ],
        "total": len(documents)
    }


@router.delete("/{document_id}")
async def delete_document(document_id: int, db: Session = Depends(get_db)) -> Dict:
    """Delete a document and all its chunks."""
    document = db.query(Document).filter(Document.id == document_id).first()
    
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    # Delete from database
    db.delete(document)
    db.commit()
    
    # TODO: Remove from Research Agent memory
    
    return {
        "message": "Document deleted successfully",
        "document_id": document_id
    }


@router.post("/reload")
async def reload_all_documents(db: Session = Depends(get_db)) -> Dict:
    """
    Reload all documents into Research Agent.
    Useful after server restart.
    """
    chat_service = get_chat_service_v2()
    chat_service._load_documents_to_research_agent(db)
    
    documents = db.query(Document).all()
    
    return {
        "message": "All documents reloaded into Research Agent",
        "documents_count": len(documents),
        "total_chunks": sum(len(doc.chunks) for doc in documents)
    }

