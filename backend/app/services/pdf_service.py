"""
PDF processing service.
Handles PDF parsing, chunking, and embedding generation.
"""
import hashlib
from typing import List, Dict, Any
from pypdf import PdfReader
from io import BytesIO
from app.core.config import settings


class PDFService:
    """Service for processing PDF files."""
    
    def extract_text_from_pdf(self, pdf_bytes: bytes, as_pages: bool = True):
        """
        Extract text from PDF file.
        
        Args:
            pdf_bytes: PDF file content as bytes
            as_pages: If True, return list of dicts with page info. If False, return single string.
            
        Returns:
            If as_pages=True: List of dicts with page number and text content
            If as_pages=False: Single string with all text
        """
        reader = PdfReader(BytesIO(pdf_bytes))
        
        if as_pages:
            pages = []
            for page_num, page in enumerate(reader.pages, start=1):
                text = page.extract_text()
                if text.strip():  # Only include non-empty pages
                    pages.append({
                        "page": page_num,
                        "text": text.strip()
                    })
            return pages
        else:
            # Return all text as single string
            all_text = []
            for page in reader.pages:
                text = page.extract_text()
                if text.strip():
                    all_text.append(text.strip())
            return "\n\n".join(all_text)
    
    def chunk_text(self, text: str, chunk_size: int = None, overlap: int = None) -> List[str]:
        """
        Split text into overlapping chunks.
        
        Args:
            text: Text to chunk
            chunk_size: Size of each chunk in characters
            overlap: Overlap between chunks in characters
            
        Returns:
            List of text chunks
        """
        if chunk_size is None:
            chunk_size = settings.chunk_size
        if overlap is None:
            overlap = settings.chunk_overlap
        
        chunks = []
        start = 0
        text_length = len(text)
        
        while start < text_length:
            end = start + chunk_size
            chunk = text[start:end]
            
            if chunk.strip():  # Only include non-empty chunks
                chunks.append(chunk.strip())
            
            start += chunk_size - overlap
        
        return chunks
    
    def calculate_hash(self, pdf_bytes: bytes) -> str:
        """
        Calculate SHA256 hash of PDF file for deduplication.
        
        Args:
            pdf_bytes: PDF file content as bytes
            
        Returns:
            SHA256 hash as hex string
        """
        return hashlib.sha256(pdf_bytes).hexdigest()
    
    def count_tokens_approx(self, text: str) -> int:
        """
        Approximate token count (simple: ~4 chars per token).
        
        Args:
            text: Text to count tokens for
            
        Returns:
            Approximate token count
        """
        return len(text) // 4


# Global instance
_pdf_service = None


def get_pdf_service() -> PDFService:
    """Get or create the global PDF service instance."""
    global _pdf_service
    if _pdf_service is None:
        _pdf_service = PDFService()
    return _pdf_service

