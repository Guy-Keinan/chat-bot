"""
API endpoints for semantic search.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Dict, Any, Optional

from app.core.database import get_db
from app.services.retrieval_service import get_retrieval_service

router = APIRouter(prefix="/api/search", tags=["search"])


class SearchRequest(BaseModel):
    """Search request model."""
    query: str
    top_k: int = 5
    document_id: Optional[int] = None


class SearchResponse(BaseModel):
    """Search response model."""
    query: str
    results: List[Dict[str, Any]]
    total_results: int


@router.post("", response_model=SearchResponse)
async def search(
    request: SearchRequest,
    db: Session = Depends(get_db)
) -> SearchResponse:
    """
    Perform semantic search on document chunks.
    
    Args:
        request: Search request with query and parameters
        db: Database session
        
    Returns:
        Search results with relevant chunks and similarity scores
    """
    if not request.query.strip():
        raise HTTPException(status_code=400, detail="Query cannot be empty")
    
    # Get retrieval service
    retrieval_service = get_retrieval_service()
    
    # Perform search
    results = retrieval_service.search(
        query=request.query,
        db=db,
        top_k=request.top_k,
        document_id=request.document_id
    )
    
    return SearchResponse(
        query=request.query,
        results=results,
        total_results=len(results)
    )

