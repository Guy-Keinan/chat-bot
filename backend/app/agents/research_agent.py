"""
Research Agent for PDF Document Search
Specialized in finding information from uploaded documents
"""
from typing import Dict, Any, List
import logging

from langchain.schema import HumanMessage, AIMessage
from langchain.text_splitter import RecursiveCharacterTextSplitter

from .base_agent import BaseAgent


logger = logging.getLogger(__name__)


class ResearchAgent(BaseAgent):
    """Agent specialized in researching information from PDF documents."""
    
    def __init__(self):
        super().__init__(
            name="Research Agent",
            description="Specialized in finding information from PDF documents, manuals, and text sources. Use for questions about instructions, procedures, how-to guides, and detailed explanations from documents.",
            tools=["pdf_search", "document_analysis", "text_extraction"]
        )
        
        # Text splitter for document processing
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=500,
            chunk_overlap=50,
            length_function=len,
        )
        
        # Simple in-memory document store (will be replaced with ChromaDB later)
        self.documents: Dict[str, List[str]] = {}
        self.document_metadata: Dict[str, Dict[str, Any]] = {}
        
    async def process_query(self, query: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Process a research query.
        
        Args:
            query: User query
            context: Additional context (may contain documents, filters, etc.)
            
        Returns:
            Response with answer, sources, and metadata
        """
        try:
            # For now, use a simple approach without embeddings
            # This will be enhanced with ChromaDB and embeddings later
            
            # Get system prompt
            system_prompt = self.get_system_prompt()
            
            # Find relevant document chunks first
            relevant_chunks = self._find_relevant_chunks(query)
            
            # Build context from relevant chunks
            context_text = ""
            if relevant_chunks:
                context_text = "\n\nRelevant information from documents:\n"
                for i, chunk in enumerate(relevant_chunks[:5]):  # Top 5 chunks
                    context_text += f"\n--- Chunk {i+1} ---\n{chunk.get('content', '')}\n"
            else:
                context_text = "\nNo relevant information found in documents."
            
            # Build messages for LLM
            messages = [
                AIMessage(content=system_prompt),
                HumanMessage(content=f"""
Research Query: {query}

Available Documents: {self._get_document_summary()}
{context_text}

Please provide a comprehensive answer based on the relevant information above.
If the information is not sufficient, clearly state what additional information is needed.
""")
            ]
            
            # Add conversation history
            messages.extend(self.conversation_history[-5:])  # Last 5 messages for context
            
            # Call LLM
            response = await self._call_llm(messages)
            
            return {
                'answer': response,
                'sources': relevant_chunks,
                'metadata': {
                    'agent': self.name,
                    'query_type': 'research',
                    'documents_searched': len(self.documents),
                    'chunks_found': len(relevant_chunks)
                }
            }
            
        except Exception as e:
            logger.error(f"Research Agent processing error: {e}")
            raise
    
    def _get_document_summary(self) -> str:
        """Get summary of available documents."""
        if not self.documents:
            logger.warning("Research Agent: No documents available!")
            return "No documents available"
        
        summary = []
        for doc_name, chunks in self.documents.items():
            summary.append(f"- {doc_name}: {len(chunks)} chunks")
        
        logger.info(f"Research Agent has {len(self.documents)} documents loaded")
        return "\n".join(summary)
    
    def _find_relevant_chunks(self, query: str) -> List[Dict[str, Any]]:
        """
        Find relevant document chunks for the query.
        This is a simplified version - will be enhanced with embeddings later.
        """
        relevant_chunks = []
        
        # Simple keyword matching (will be replaced with semantic search)
        query_words = query.lower().split()
        
        logger.info(f"Searching for query words: {query_words}")
        logger.info(f"Total documents: {len(self.documents)}")
        
        for doc_name, chunks in self.documents.items():
            logger.info(f"Searching in document '{doc_name}' with {len(chunks)} chunks")
            for i, chunk in enumerate(chunks):
                # Handle both string chunks (old) and dict chunks (new)
                if isinstance(chunk, dict):
                    chunk_text = chunk['text']
                    page_num = chunk.get('page', 1)
                    if i < 3:  # Log first 3 chunks for debugging
                        logger.debug(f"Chunk {i}: page={page_num}, text_preview={chunk_text[:50]}...")
                else:
                    chunk_text = chunk
                    page_num = 1  # Default for old format
                    if i < 3:
                        logger.debug(f"Chunk {i}: OLD FORMAT (string), page={page_num}")
                
                chunk_lower = chunk_text.lower()
                
                # Count matching words
                matches = sum(1 for word in query_words if word in chunk_lower)
                
                if matches > 0:
                    # Get document metadata
                    doc_metadata = self.document_metadata.get(doc_name, {})
                    
                    relevant_chunks.append({
                        'type': 'pdf',
                        'document_title': doc_metadata.get('title', doc_metadata.get('filename', 'Unknown')),
                        'page': page_num,
                        'similarity': matches / len(query_words),
                        'content': chunk_text,
                        'chunk_index': i,
                        'metadata': doc_metadata
                    })
        
        logger.info(f"Found {len(relevant_chunks)} matching chunks")
        
        # Sort by relevance score
        relevant_chunks.sort(key=lambda x: x['similarity'], reverse=True)
        
        # Get unique pages (one chunk per page)
        unique_pages = []
        seen_pages = set()
        
        for chunk in relevant_chunks:
            page = chunk['page']
            if page not in seen_pages:
                unique_pages.append(chunk)
                seen_pages.add(page)
                if len(unique_pages) >= 3:
                    break
        
        logger.info(f"Returning {len(unique_pages)} unique pages: {[c['page'] for c in unique_pages]}")
        return unique_pages
    
    def add_document(self, name: str, content: str):
        """
        Add a document to the agent's knowledge base.
        
        Args:
            name: Document name
            content: Document content
        """
        try:
            # Split document into chunks
            chunks = self.text_splitter.split_text(content)
            
            # Store chunks
            self.documents[name] = chunks
            
            logger.info(f"Added document '{name}' with {len(chunks)} chunks")
            
        except Exception as e:
            logger.error(f"Error adding document '{name}': {e}")
            raise
    
    def remove_document(self, name: str):
        """Remove a document from the knowledge base."""
        if name in self.documents:
            del self.documents[name]
            logger.info(f"Removed document '{name}'")
    
    def get_document_list(self) -> List[str]:
        """Get list of available documents."""
        return list(self.documents.keys())
    
    def get_document_stats(self) -> Dict[str, Any]:
        """Get statistics about available documents."""
        total_chunks = sum(len(chunks) for chunks in self.documents.values())
        
        return {
            'total_documents': len(self.documents),
            'total_chunks': total_chunks,
            'documents': {
                name: len(chunks) for name, chunks in self.documents.items()
            }
        }
    
    def get_status(self) -> Dict[str, Any]:
        """Get enhanced status information."""
        base_status = super().get_status()
        base_status.update({
            'document_count': len(self.documents),
            'total_chunks': sum(len(chunks) for chunks in self.documents.values()),
            'documents': list(self.documents.keys())
        })
        return base_status
