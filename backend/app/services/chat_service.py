"""
Chat service that combines retrieval and LLM for conversational responses.
"""
import ollama
from typing import List, Dict, Any
from sqlalchemy.orm import Session

from app.services.retrieval_service import get_retrieval_service


class ChatService:
    """Service for generating chat responses using RAG + LLM."""
    
    def __init__(self, model: str = "llama3.2"):
        """
        Initialize the chat service.
        
        Args:
            model: Name of the Ollama model to use
        """
        self.model = model
        self.retrieval_service = get_retrieval_service()
    
    def create_prompt(self, query: str, chunks: List[Dict[str, Any]]) -> str:
        """
        Create a prompt for the LLM with context from retrieved chunks.
        
        Args:
            query: User's question
            chunks: Retrieved relevant chunks
            
        Returns:
            Formatted prompt string
        """
        context = ""
        for i, chunk in enumerate(chunks, 1):
            context += f"\n[Source {i} - Page {chunk['page']}]:\n{chunk['text']}\n"
        
        prompt = f"""You are a helpful assistant answering questions based on provided documentation.

Use the following information from the documentation to answer the user's question. 
If the information provided doesn't contain the answer, say so clearly.
Always cite the page numbers when referencing specific information.

DOCUMENTATION:
{context}

USER QUESTION: {query}

ANSWER (be clear, concise, and cite page numbers):"""
        
        return prompt
    
    def chat(
        self,
        query: str,
        db: Session,
        top_k: int = 5,
        document_id: int = None
    ) -> Dict[str, Any]:
        """
        Generate a chat response using RAG + LLM.
        
        Args:
            query: User's question
            db: Database session
            top_k: Number of chunks to retrieve
            document_id: Optional - filter by specific document
            
        Returns:
            Dictionary with answer, sources, and metadata
        """
        # Step 1: Retrieve relevant chunks
        chunks = self.retrieval_service.search(
            query=query,
            db=db,
            top_k=top_k,
            document_id=document_id
        )
        
        if not chunks:
            return {
                "answer": "I couldn't find any relevant information in the documentation to answer your question.",
                "sources": [],
                "model": self.model
            }
        
        # Step 2: Create prompt with context
        prompt = self.create_prompt(query, chunks)
        
        # Step 3: Generate response with LLM
        try:
            response = ollama.chat(
                model=self.model,
                messages=[
                    {
                        "role": "user",
                        "content": prompt
                    }
                ]
            )
            
            answer = response['message']['content']
            
        except Exception as e:
            return {
                "answer": f"Error generating response: {str(e)}",
                "sources": chunks,
                "model": self.model,
                "error": str(e)
            }
        
        # Step 4: Format response with sources
        sources = [
            {
                "document_title": chunk["document_title"],
                "page": chunk["page"],
                "similarity": chunk["similarity"]
            }
            for chunk in chunks
        ]
        
        return {
            "answer": answer,
            "sources": sources,
            "model": self.model,
            "chunks_used": len(chunks)
        }


# Global instance
_chat_service = None


def get_chat_service() -> ChatService:
    """Get or create the global chat service instance."""
    global _chat_service
    if _chat_service is None:
        _chat_service = ChatService()
    return _chat_service

