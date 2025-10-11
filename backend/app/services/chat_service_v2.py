"""
Chat Service V2 - Multi-Agent System Integration
Replaces the old chat_service.py with the new Orchestrator-based approach
"""
import json
import logging
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session

from app.agents import AgentOrchestrator
from app.models.database import Document
from app.services.pdf_service import PDFService


logger = logging.getLogger(__name__)


class ChatServiceV2:
    """Chat service using the new multi-agent orchestrator."""
    
    def __init__(self):
        """Initialize chat service with orchestrator."""
        self.orchestrator = AgentOrchestrator()
        self.pdf_service = PDFService()
        logger.info("ChatServiceV2 initialized with Orchestrator")
    
    def _load_documents_to_research_agent(self, db: Session, document_id: Optional[int] = None):
        """
        Load PDF documents into the Research Agent.
        
        Args:
            db: Database session
            document_id: Optional specific document ID to load
        """
        try:
            # Get Research Agent
            research_agent = self.orchestrator.agents.get('research')
            if not research_agent:
                logger.warning("Research Agent not found in orchestrator")
                return
            
            # Query documents
            query = db.query(Document)
            if document_id:
                query = query.filter(Document.id == document_id)
            
            documents = query.all()
            
            if not documents:
                logger.warning(f"No documents found (document_id={document_id})")
                return
            
            # Load each document
            for doc in documents:
                try:
                    # Check if we have chunks in DB
                    if doc.chunks and len(doc.chunks) > 0:
                        # Load from chunks with page info
                        chunks_with_pages = []
                        for chunk in doc.chunks:
                            page_num = chunk.page or 1
                            chunks_with_pages.append({
                                'text': chunk.text,
                                'page': page_num,
                                'metadata': json.loads(chunk.metadata_json) if chunk.metadata_json else {}
                            })
                        
                        # Store chunks with page info directly in Research Agent
                        research_agent.documents[f"doc_{doc.id}"] = chunks_with_pages
                        
                        # Store metadata separately
                        research_agent.document_metadata[f"doc_{doc.id}"] = {
                            'document_id': doc.id,
                            'title': doc.title or doc.source,
                            'filename': doc.source
                        }
                        
                        logger.info(f"Loaded document '{doc.title or doc.source}' (ID: {doc.id}) into Research Agent with {len(chunks_with_pages)} chunks")
                    else:
                        logger.warning(f"No chunks found for document {doc.id}")
                        continue
                    
                except Exception as e:
                    logger.error(f"Error loading document {doc.id}: {e}")
            
        except Exception as e:
            logger.error(f"Error loading documents to Research Agent: {e}")
    
    async def process_query(
        self,
        query: str,
        db: Session,
        document_id: Optional[int] = None,
        top_k: int = 3
    ) -> Dict[str, Any]:
        """
        Process a chat query using the orchestrator.
        
        Args:
            query: User query
            db: Database session
            document_id: Optional document ID to restrict search
            top_k: Number of results to retrieve
            
        Returns:
            Response with answer, sources, and metadata
        """
        try:
            logger.info(f"ChatServiceV2 processing query: {query[:100]}...")
            
            # ALWAYS load documents into Research Agent before each query
            # This ensures documents are available even after server reload
            self._load_documents_to_research_agent(db, document_id)
            
            # Prepare context
            context = {
                'db': db,
                'document_id': document_id,
                'top_k': top_k
            }
            
            # Process through orchestrator
            result = await self.orchestrator.process_query(query, context)
            
            # Format response for API compatibility
            formatted_response = self._format_response(result)
            
            logger.info("ChatServiceV2 completed processing")
            return formatted_response
            
        except Exception as e:
            logger.error(f"ChatServiceV2 error: {e}")
            return {
                'answer': f"Sorry, I encountered an error: {str(e)}",
                'sources': [],
                'model': 'error',
                'chunks_used': 0,
                'tools_used': [],
                'error': str(e)
            }
    
    async def process_query_stream(
        self,
        query: str,
        db: Session,
        document_id: Optional[int] = None,
        top_k: int = 3
    ):
        """
        Process a chat query with streaming response.
        
        This is a simplified version - full streaming will be added later.
        For now, it processes the full query and yields the complete response.
        
        Args:
            query: User query
            db: Database session
            document_id: Optional document ID
            top_k: Number of results
            
        Yields:
            Stream chunks in SSE format
        """
        try:
            # Send metadata first
            yield {
                'type': 'metadata',
                'data': {
                    'status': 'processing',
                    'agents': list(self.orchestrator.agents.keys())
                }
            }
            
            # Process query (non-streaming for now)
            result = await self.process_query(query, db, document_id, top_k)
            
            logger.info(f"Result from process_query: answer length={len(result.get('answer', ''))}, sources count={len(result.get('sources', []))}")
            
            # Send sources
            if result.get('sources'):
                logger.info(f"Sending sources: {result['sources']}")
                yield {
                    'type': 'sources',
                    'data': result['sources']
                }
            else:
                logger.warning("No sources in result!")
            
            # Send answer as content (stream word by word)
            answer = result['answer']
            words = answer.split(' ')
            current_text = ""
            
            for word in words:
                current_text += word + " "
                yield {
                    'type': 'content',
                    'content': word + " "
                }
                # Small delay for streaming effect
                import asyncio
                await asyncio.sleep(0.05)  # 50ms delay between words
            
            # Send completion metadata
            yield {
                'type': 'metadata',
                'data': {
                    'tools_used': result.get('tools_used', []),
                    'query_type': result.get('query_type'),
                    'model': result.get('model')
                }
            }
            
            # Send done signal
            yield {
                'type': 'done'
            }
            
        except Exception as e:
            logger.error(f"ChatServiceV2 streaming error: {e}")
            yield {
                'type': 'error',
                'error': str(e)
            }
    
    def _format_response(self, orchestrator_result: Dict[str, Any]) -> Dict[str, Any]:
        """
        Format orchestrator response to match API response model.
        
        Args:
            orchestrator_result: Result from orchestrator
            
        Returns:
            Formatted response for API
        """
        # Extract metadata
        metadata = orchestrator_result.get('metadata', {})
        orchestrator_meta = metadata.get('orchestrator', {})
        
        # Get agents used
        agents_used = orchestrator_meta.get('agents_used', [])
        
        # Format sources for API
        formatted_sources = []
        for source in orchestrator_result.get('sources', []):
            source_type = source.get('type', 'unknown')
            
            if source_type == 'pdf':
                formatted_sources.append({
                    'type': 'pdf',
                    'document_title': source.get('document_title', source.get('metadata', {}).get('title', 'Unknown')),
                    'page': source.get('page', source.get('metadata', {}).get('page', 1)),
                    'similarity': source.get('similarity', 0.0)
                })
            elif source_type == 'sql':
                formatted_sources.append({
                    'type': 'database',
                    'description': f"SQL Query ({source.get('result_count', 0)} results)",
                    'template': source.get('query', '')
                })
            else:
                formatted_sources.append(source)
        
        # Determine model used
        agents_metadata = metadata.get('agents', {})
        model = 'multi-agent'
        if agents_metadata:
            first_agent_meta = list(agents_metadata.values())[0]
            model = f"{first_agent_meta.get('llm_provider', 'unknown')}-{first_agent_meta.get('llm_model', 'unknown')}"
        
        return {
            'answer': orchestrator_result.get('answer', ''),
            'sources': formatted_sources,
            'model': model,
            'chunks_used': len(orchestrator_result.get('sources', [])),
            'tools_used': agents_used,
            'query_type': 'multi-agent',
            'sql_results_count': sum(
                1 for s in orchestrator_result.get('sources', [])
                if s.get('type') == 'sql'
            )
        }
    
    def get_status(self) -> Dict[str, Any]:
        """Get service status."""
        return {
            'service': 'ChatServiceV2',
            'orchestrator': self.orchestrator.get_status()
        }


# Singleton instance
_chat_service_v2: Optional[ChatServiceV2] = None


def get_chat_service_v2() -> ChatServiceV2:
    """Get or create ChatServiceV2 singleton instance."""
    global _chat_service_v2
    if _chat_service_v2 is None:
        _chat_service_v2 = ChatServiceV2()
    return _chat_service_v2

