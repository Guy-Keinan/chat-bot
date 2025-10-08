"""
API endpoints for document management (PDF upload and ingestion).
"""
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import Dict
import json

from app.core.database import get_db
from app.models.database import Document, Chunk
from app.services.pdf_service import get_pdf_service
from app.services.embedding_service import get_embedding_service

router = APIRouter(prefix="/api/documents", tags=["documents"])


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
                "filename": doc.filename,
                "title": doc.title,
                "uploaded_at": doc.uploaded_at.isoformat() if doc.uploaded_at else None,
                "page_count": doc.page_count,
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
    Upload and process a PDF file.
    
    Steps:
    1. Read PDF content
    2. Calculate hash for deduplication
    3. Extract text from each page
    4. Chunk the text
    5. Generate embeddings for each chunk
    6. Store in database
    """
    # Validate file type
    if not file.filename.endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")
    
    # Read file content
    pdf_bytes = await file.read()
    
    # Get services
    pdf_service = get_pdf_service()
    embedding_service = get_embedding_service()
    
    # Calculate hash for deduplication
    file_hash = pdf_service.calculate_hash(pdf_bytes)
    
    # Check if document already exists
    existing_doc = db.query(Document).filter(Document.hash == file_hash).first()
    if existing_doc:
        return {
            "message": "Document already exists",
            "document_id": existing_doc.id,
            "title": existing_doc.title,
            "chunks_count": len(existing_doc.chunks)
        }
    
    # Extract text from PDF
    pages = pdf_service.extract_text_from_pdf(pdf_bytes)
    
    if not pages:
        raise HTTPException(status_code=400, detail="Could not extract text from PDF")
    
    # Create document record
    document = Document(
        title=file.filename,
        source=file.filename,
        uri=f"uploads/{file.filename}",
        hash=file_hash
    )
    db.add(document)
    db.flush()  # Get document.id without committing
    
    # Process each page
    all_chunks = []
    for page_data in pages:
        page_num = page_data["page"]
        page_text = page_data["text"]
        
        # Chunk the page text
        chunks = pdf_service.chunk_text(page_text)
        
        for chunk_text in chunks:
            # Generate embedding
            embedding = embedding_service.encode(chunk_text)
            
            # Create chunk record
            chunk = Chunk(
                document_id=document.id,
                text=chunk_text,
                tokens=pdf_service.count_tokens_approx(chunk_text),
                page=page_num,
                metadata_json=json.dumps({"page": page_num}),
                embedding=embedding.tobytes()  # Store as binary
            )
            all_chunks.append(chunk)
    
    # Add all chunks to database
    db.add_all(all_chunks)
    db.commit()
    
    return {
        "message": "PDF uploaded and processed successfully",
        "document_id": document.id,
        "title": document.title,
        "pages": len(pages),
        "chunks_count": len(all_chunks),
        "embedding_dimension": embedding_service.get_dimension()
    }


@router.get("/list")
async def list_documents(db: Session = Depends(get_db)) -> Dict:
    """List all uploaded documents."""
    documents = db.query(Document).all()
    
    return {
        "documents": [
            {
                "id": doc.id,
                "title": doc.title,
                "source": doc.source,
                "created_at": doc.created_at.isoformat(),
                "chunks_count": len(doc.chunks)
            }
            for doc in documents
        ]
    }


@router.delete("/{document_id}")
async def delete_document(document_id: int, db: Session = Depends(get_db)) -> Dict:
    """Delete a document and all its chunks."""
    document = db.query(Document).filter(Document.id == document_id).first()
    
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    db.delete(document)
    db.commit()
    
    return {"message": "Document deleted successfully"}

