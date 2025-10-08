"""
Retrieval service for semantic search in document chunks.
"""
import numpy as np
import logging
from typing import List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.database import Chunk, Document

logger = logging.getLogger(__name__)
from app.services.embedding_service import get_embedding_service


class RetrievalService:
    """Service for retrieving relevant chunks based on semantic similarity."""
    
    def __init__(self):
        self.embedding_service = get_embedding_service()
    
    def cosine_similarity(self, vec1: np.ndarray, vec2: np.ndarray) -> float:
        """
        Calculate cosine similarity between two vectors.
        
        Args:
            vec1: First vector
            vec2: Second vector
            
        Returns:
            Similarity score between -1 and 1 (higher is more similar)
        """
        dot_product = np.dot(vec1, vec2)
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        return dot_product / (norm1 * norm2)
    
    def search(
        self,
        query: str,
        db: Session,
        top_k: int = 5,
        document_id: int = None
    ) -> List[Dict[str, Any]]:
        """
        Search for relevant chunks based on semantic similarity.
        
        Args:
            query: Search query text
            db: Database session
            top_k: Number of top results to return
            document_id: Optional - filter by specific document
            
        Returns:
            List of relevant chunks with similarity scores
        """
        # Generate embedding for the query
        query_embedding = self.embedding_service.encode(query)
        
        # Build query to get all chunks
        chunks_query = db.query(Chunk, Document).join(Document)
        
        if document_id:
            chunks_query = chunks_query.filter(Chunk.document_id == document_id)
        
        chunks = chunks_query.all()
        
        if not chunks:
            return []
        
        # Calculate similarity for each chunk
        results = []
        for chunk, document in chunks:
            # Convert binary embedding back to numpy array
            chunk_embedding = np.frombuffer(chunk.embedding, dtype=np.float32)
            
            # Calculate similarity
            similarity = self.cosine_similarity(query_embedding, chunk_embedding)
            
            results.append({
                "chunk_id": chunk.id,
                "document_id": document.id,
                "document_title": document.title,
                "page": chunk.page,
                "text": chunk.text,
                "tokens": chunk.tokens,
                "similarity": float(similarity)
            })
        
        # Sort by similarity (highest first) and filter by threshold
        results.sort(key=lambda x: x["similarity"], reverse=True)
        
        # Filter out chunks with very low similarity (likely irrelevant)
        # Typical threshold: 0.3-0.4 for semantic similarity
        # Increased to 0.45 to prevent cross-brand answers (Toyota vs Tesla)
        SIMILARITY_THRESHOLD = 0.45
        relevant_results = [r for r in results if r["similarity"] >= SIMILARITY_THRESHOLD]
        
        # STRICT Tesla-specific relevance check
        # Only return chunks that explicitly mention Tesla/Tesla-specific terms
        tesla_relevant = []
        tesla_keywords = ['tesla', 'model y', 'model s', 'model x', 'model 3', 'tesla vehicle', 'tesla car']
        
        # Also check for non-Tesla brands to reject them
        non_tesla_keywords = ['toyota', 'hyundai', 'honda', 'bmw', 'mercedes', 'audi', 'ford', 'chevrolet', 'nissan', 'volkswagen']
        
        for result in relevant_results:
            text_lower = result['text'].lower()
            
            # REJECT chunks that mention non-Tesla brands
            if any(brand in text_lower for brand in non_tesla_keywords):
                logger.info(f"Rejected chunk (non-Tesla brand): {result['text'][:100]}...")
                continue
            
            # ACCEPT chunks that mention Tesla
            if any(keyword in text_lower for keyword in tesla_keywords):
                tesla_relevant.append(result)
                logger.info(f"Accepted Tesla chunk: {result['text'][:100]}...")
            # Keep very high similarity results (0.7+) even without Tesla mention (might be specs)
            elif result['similarity'] > 0.7:
                tesla_relevant.append(result)
                logger.info(f"Accepted high-similarity chunk: {result['text'][:100]}...")
            else:
                logger.info(f"Rejected chunk (no Tesla mention, similarity {result['similarity']:.3f}): {result['text'][:100]}...")
        
        # Log similarity filtering
        if len(results) > 0:
            max_similarity = max(r["similarity"] for r in results)
            logger.info(f"Retrieval: Found {len(results)} chunks, max similarity: {max_similarity:.3f}")
            logger.info(f"Similarity filter: {len(relevant_results)}/{len(results)} chunks above threshold {SIMILARITY_THRESHOLD}")
            logger.info(f"Tesla relevance filter: {len(tesla_relevant)}/{len(relevant_results)} chunks Tesla-relevant")
        
        # Return top_k relevant results (or fewer if not enough meet threshold)
        return tesla_relevant[:top_k]


# Global instance
_retrieval_service = None


def get_retrieval_service() -> RetrievalService:
    """Get or create the global retrieval service instance."""
    global _retrieval_service
    if _retrieval_service is None:
        _retrieval_service = RetrievalService()
    return _retrieval_service

