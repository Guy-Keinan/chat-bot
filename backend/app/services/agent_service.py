"""
Agent Orchestrator - decides which tools to use (PDF, SQL, or both).
"""
import logging
import time
from typing import Dict, Any, List
from sqlalchemy.orm import Session

from app.services.retrieval_service import get_retrieval_service
from app.services.sql_service import get_sql_service
from app.services.chat_service import get_chat_service
from app.core.config import settings
import ollama

# Configure logger
logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)


class AgentService:
    """
    Agent that orchestrates between different data sources.
    Decides whether to use PDF, SQL, or both based on the query.
    """
    
    def __init__(self, model: str = None):
        """Initialize agent with services."""
        self.model = model or settings.llm_model
        self.retrieval_service = get_retrieval_service()
        self.sql_service = get_sql_service()
    
    def _check_query_relevance(self, query: str) -> bool:
        """
        Use LLM to determine if the query is relevant to Tesla Model Y.
        
        This is more robust than keyword matching as it understands context.
        
        Args:
            query: User's question
            
        Returns:
            True if relevant to Tesla Model Y, False otherwise
        """
        # Create a classification prompt
        classification_prompt = f"""You are a query classifier for a Tesla Model Y assistant.

Your task: Determine if the following question is relevant to Tesla Model Y.

Rules:
1. Answer ONLY with "YES" or "NO"
2. "YES" if the question is about:
   - Tesla Model Y specifically
   - Tesla vehicles in general (Model S, X, 3, Y, Cybertruck)
   - Electric vehicles when context suggests Tesla
   - General car questions (without brand) that could apply to Tesla
   - Questions that mention "Tesla" or "the Tesla" (referring to Tesla vehicles)
   - Generic car questions about charging, driving, maintenance (assume Tesla)
3. "NO" if the question is about:
   - Other specific car brands (Toyota Camry, BMW 3 Series, Honda Civic, etc.)
   - Unrelated topics (weather, food, general knowledge)
   - Personal questions not related to Tesla or cars

IMPORTANT: If the question mentions "Tesla" or "the Tesla", answer YES.
IMPORTANT: If it's a general car question without mentioning another brand, answer YES.

Question: "{query}"

Answer (YES or NO):"""
        
        try:
            # Call LLM for quick classification
            response = ollama.chat(
                model=self.model,
                messages=[{"role": "user", "content": classification_prompt}]
            )
            
            answer = response['message']['content'].strip().upper()
            
            # Parse response
            if 'YES' in answer:
                logger.info(f"LLM Classifier: RELEVANT - {query}")
                return True
            elif 'NO' in answer:
                logger.info(f"LLM Classifier: NOT RELEVANT - {query}")
                return False
            else:
                # If unclear, be conservative and allow it
                logger.warning(f"LLM Classifier: UNCLEAR response '{answer}' - allowing query")
                return True
                
        except Exception as e:
            # If LLM fails, be conservative and allow the query
            logger.error(f"LLM Classifier failed: {str(e)} - allowing query")
            return True
    
    def classify_query(self, query: str) -> str:
        """
        Classify the query type to determine which tool to use.
        
        Query types:
        - 'exact_value': Specific numbers/specs -> SQL
        - 'how_to': Instructions/procedures -> PDF
        - 'explanation': Detailed explanations -> PDF
        - 'hybrid': Needs both SQL and PDF
        - 'not_tesla': Non-Tesla brand queries -> Reject immediately
        
        Args:
            query: User's question
            
        Returns:
            Query type classification
        """
        query_lower = query.lower()
        
        # Smart LLM-based relevance check
        # Use the LLM to determine if the query is about Tesla Model Y
        is_relevant = self._check_query_relevance(query)
        
        if not is_relevant:
            logger.info(f"Query rejected by LLM - not relevant to Tesla Model Y: {query}")
            return 'not_tesla'
        
        # Exact value indicators (SQL)
        exact_indicators = [
            'what is the', 'how much', 'how many', 'what are the specs',
            'specification', 'capacity', 'pressure', 'weight', 'horsepower',
            'kwh', 'psi', 'kg', 'range', 'warranty duration'
        ]
        
        # How-to indicators (PDF)
        howto_indicators = [
            'how to', 'how do i', 'steps to', 'procedure', 'instructions',
            'way to', 'method to'
        ]
        
        # Explanation indicators (PDF)
        explanation_indicators = [
            'explain', 'what does', 'why', 'what happens when', 'tell me about',
            'describe', 'what should i know', 'tell me about', 'what are the benefits'
        ]
        
        # Check for exact value queries
        exact_score = sum(1 for indicator in exact_indicators if indicator in query_lower)
        
        # Check for how-to queries
        howto_score = sum(1 for indicator in howto_indicators if indicator in query_lower)
        
        # Check for explanation queries
        explanation_score = sum(1 for indicator in explanation_indicators if indicator in query_lower)
        
        # Determine query type
        if howto_score > 0 and exact_score > 0:
            return 'hybrid'  # Both
        elif howto_score > 0:
            return 'how_to'  # PDF
        elif explanation_score > 0 and exact_score > 0:
            return 'hybrid'  # Both
        elif explanation_score > 0:
            return 'explanation'  # PDF
        elif exact_score > 0:
            return 'exact_value'  # SQL
        
        # Default: try SQL first, fallback to PDF
        return 'auto'
    
    def format_sql_results(self, sql_response: Dict[str, Any]) -> str:
        """
        Format SQL results into readable text.
        
        Args:
            sql_response: Response from SQL service
            
        Returns:
            Formatted text
        """
        if not sql_response.get('success'):
            return ""
        
        results = sql_response.get('results', [])
        if not results:
            return ""
        
        description = sql_response.get('description', 'Database query')
        formatted = f"Database Results ({description}):\n"
        for result in results:
            for key, value in result.items():
                if value is not None:
                    formatted += f"  - {key}: {value}\n"
        
        return formatted
    
    def create_hybrid_prompt(
        self,
        query: str,
        pdf_chunks: List[Dict[str, Any]],
        sql_results: str
    ) -> str:
        """
        Create a concise prompt that combines PDF and SQL data.
        
        Args:
            query: User's question
            pdf_chunks: Retrieved PDF chunks
            sql_results: Formatted SQL results
            
        Returns:
            Optimized prompt
        """
        # PDF context - more concise
        pdf_context = ""
        if pdf_chunks:
            for i, chunk in enumerate(pdf_chunks, 1):
                # Truncate very long chunks to max 250 chars
                text = chunk['text'][:250] + "..." if len(chunk['text']) > 250 else chunk['text']
                pdf_context += f"[P{chunk['page']}]: {text}\n"
        
        prompt = f"""Answer this question using the data below. Be concise and cite sources.

{sql_results if sql_results else ""}
{pdf_context if pdf_context else ""}

Q: {query}
A:"""
        
        return prompt
    
    def process_query_stream(
        self,
        query: str,
        db: Session,
        document_id: int = None,
        top_k: int = 3
    ):
        """
        Stream-enabled version of process_query.
        Yields tokens as they're generated by the LLM.
        
        Args:
            query: User's question
            db: Database session
            document_id: Optional PDF document filter
            top_k: Number of PDF chunks to retrieve
            
        Yields:
            Chunks of the response (text tokens or metadata)
        """
        logger.info(f"\n{'='*60}")
        logger.info(f"AGENT ORCHESTRATOR - New Query (STREAMING)")
        logger.info(f"{'='*60}")
        logger.info(f"Query: {query}")
        
        # Timers
        classification_start = time.time()
        
        # Step 1: Classify query
        query_type = self.classify_query(query)
        classification_time = time.time() - classification_start
        logger.info(f"Query Classification: {query_type.upper()} ({classification_time*1000:.0f}ms)")
        
        tools_used = []
        pdf_chunks = []
        sql_results_text = ""
        sql_results_raw = None
        
        # Step 2: Execute based on classification (same logic as non-streaming)
        if query_type == 'not_tesla':
            logger.info("Decision: NOT_TESLA -> Rejecting query")
            yield {
                "type": "metadata",
                "tools_used": ['rejection'],
                "query_type": query_type,
                "sources": [],
                "chunks_used": 0,
                "sql_results_count": 0
            }
            yield {
                "type": "content",
                "text": "I can only help with questions about Tesla Model Y. I don't have information about other car brands."
            }
            yield {"type": "done"}
            return
        elif query_type == 'exact_value':
            logger.info("Decision: EXACT_VALUE -> Using SQL Database")
            tools_used.append('sql')
            logger.info("Executing SQL query...")
            sql_results_raw = self.sql_service.query(query, db)
            sql_results_text = self.format_sql_results(sql_results_raw)
            
            if sql_results_raw.get('success'):
                query_time = sql_results_raw.get('query_time', 0)
                if query_time < 0.1:
                    logger.info(f"SQL Results: Found {sql_results_raw.get('count', 0)} records (CACHED! {query_time:.3f}s)")
                else:
                    logger.info(f"SQL Results: Found {sql_results_raw.get('count', 0)} records (DB query: {query_time:.3f}s)")
            else:
                logger.info("SQL Results: No matching template found")
            
            if not sql_results_raw.get('success'):
                logger.info("Fallback: Searching PDF Manual...")
                tools_used.append('pdf_fallback')
                pdf_chunks = self.retrieval_service.search(query, db, top_k, document_id)
                logger.info(f"PDF Results: Found {len(pdf_chunks)} chunks")
        
        elif query_type == 'how_to' or query_type == 'explanation':
            logger.info(f"Decision: {query_type.upper()} -> Using PDF Manual Only")
            tools_used.append('pdf')
            logger.info("Searching PDF Manual...")
            pdf_chunks = self.retrieval_service.search(query, db, top_k, document_id)
            logger.info(f"PDF Results: Found {len(pdf_chunks)} chunks")
        
        elif query_type == 'hybrid':
            logger.info("Decision: HYBRID -> Using Both SQL + PDF")
            tools_used.extend(['sql', 'pdf'])
            logger.info("Executing SQL query...")
            sql_results_raw = self.sql_service.query(query, db)
            sql_results_text = self.format_sql_results(sql_results_raw)
            if sql_results_raw.get('success'):
                query_time = sql_results_raw.get('query_time', 0)
                if query_time < 0.1:
                    logger.info(f"SQL Results: Found {sql_results_raw.get('count', 0)} records (CACHED! {query_time:.3f}s)")
                else:
                    logger.info(f"SQL Results: Found {sql_results_raw.get('count', 0)} records (DB query: {query_time:.3f}s)")
            else:
                logger.info("SQL Results: No data")
            
            logger.info("Searching PDF Manual...")
            pdf_chunks = self.retrieval_service.search(query, db, top_k, document_id)
            logger.info(f"PDF Results: Found {len(pdf_chunks)} chunks")
        
        else:  # auto
            logger.info("Decision: AUTO -> Probing SQL then PDF")
            tools_used.append('sql_probe')
            logger.info("Probing SQL database...")
            sql_results_raw = self.sql_service.query(query, db)
            
            if sql_results_raw.get('success'):
                sql_results_text = self.format_sql_results(sql_results_raw)
                logger.info(f"SQL Probe: Success! Found {sql_results_raw.get('count', 0)} records")
            else:
                logger.info("SQL Probe: No results, adding PDF fallback")
                tools_used.append('pdf_fallback')
            
            logger.info("Searching PDF Manual...")
            pdf_chunks = self.retrieval_service.search(query, db, top_k, document_id)
            logger.info(f"PDF Results: Found {len(pdf_chunks)} chunks")
        
        # Prepare sources metadata
        sources = []
        for chunk in pdf_chunks[:3]:
            sources.append({
                "type": "pdf",
                "document_title": chunk["document_title"],
                "page": chunk["page"],
                "similarity": chunk["similarity"]
            })
        
        if sql_results_raw and sql_results_raw.get('success'):
            sources.append({
                "type": "database",
                "description": sql_results_raw.get('description', 'Database query'),
                "template": sql_results_raw.get('template', 'unknown')
            })
        
        # Send metadata first
        yield {
            "type": "metadata",
            "tools_used": tools_used,
            "query_type": query_type,
            "sources": sources,
            "chunks_used": len(pdf_chunks),
            "sql_results_count": sql_results_raw.get('count', 0) if sql_results_raw else 0
        }
        
        # Step 3: Check if we have data
        if not pdf_chunks and not sql_results_text:
            yield {
                "type": "content",
                "text": "I couldn't find any relevant information to answer your question."
            }
            yield {"type": "done"}
            return
        
        # Create prompt
        prompt = self.create_hybrid_prompt(query, pdf_chunks, sql_results_text)
        prompt_length = len(prompt)
        prompt_words = len(prompt.split())
        
        # Stream LLM response
        logger.info(f"Streaming LLM response (prompt: {prompt_words} words, {prompt_length} chars)...")
        llm_start = time.time()
        first_token_time = None
        
        try:
            stream = ollama.chat(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                stream=True  # Enable streaming!
            )
            
            for chunk in stream:
                if 'message' in chunk and 'content' in chunk['message']:
                    content = chunk['message']['content']
                    
                    # Log time to first token
                    if first_token_time is None:
                        first_token_time = time.time() - llm_start
                        logger.info(f"⚡ First token received: {first_token_time:.2f}s (User sees response now!)")
                    
                    yield {
                        "type": "content",
                        "text": content
                    }
            
            llm_time = time.time() - llm_start
            logger.info(f"LLM Streaming completed ({llm_time:.2f}s)")
            
        except Exception as e:
            logger.error(f"Error streaming LLM response: {str(e)}")
            yield {
                "type": "error",
                "error": str(e)
            }
        
        # Send completion signal
        yield {"type": "done"}
        
        logger.info(f"Final Summary:")
        logger.info(f"  - Tools Used: {', '.join(tools_used)}")
        logger.info(f"  - PDF Chunks: {len(pdf_chunks)}")
        logger.info(f"  - SQL Records: {sql_results_raw.get('count', 0) if sql_results_raw else 0}")
        logger.info(f"  - Sources: {len(sources)}")
        logger.info(f"{'='*60}\n")
    
    def process_query(
        self,
        query: str,
        db: Session,
        document_id: int = None,
        top_k: int = 5
    ) -> Dict[str, Any]:
        """
        Main agent function: decides which tools to use and generates response.
        
        Args:
            query: User's question
            db: Database session
            document_id: Optional PDF document filter
            top_k: Number of PDF chunks to retrieve
            
        Returns:
            Complete response with answer and metadata
        """
        logger.info(f"\n{'='*60}")
        logger.info(f"AGENT ORCHESTRATOR - New Query")
        logger.info(f"{'='*60}")
        logger.info(f"Query: {query}")
        
        # Timers
        classification_start = time.time()
        
        # Step 1: Classify query
        query_type = self.classify_query(query)
        classification_time = time.time() - classification_start
        logger.info(f"Query Classification: {query_type.upper()} ({classification_time*1000:.0f}ms)")
        
        tools_used = []
        pdf_chunks = []
        sql_results_text = ""
        sql_results_raw = None
        
        # Step 2: Execute based on classification
        if query_type == 'not_tesla':
            logger.info("Decision: NOT_TESLA -> Rejecting query")
            return {
                "answer": "I can only help with questions about Tesla Model Y. I don't have information about other car brands.",
                "sources": [],
                "tools_used": ['rejection'],
                "query_type": query_type,
                "model": self.model
            }
        elif query_type == 'exact_value':
            logger.info("Decision: EXACT_VALUE -> Using SQL Database")
            # Try SQL first
            tools_used.append('sql')
            logger.info("Executing SQL query...")
            sql_results_raw = self.sql_service.query(query, db)
            sql_results_text = self.format_sql_results(sql_results_raw)
            
            if sql_results_raw.get('success'):
                query_time = sql_results_raw.get('query_time', 0)
                if query_time < 0.1:
                    logger.info(f"SQL Results: Found {sql_results_raw.get('count', 0)} records (CACHED! {query_time:.3f}s)")
                else:
                    logger.info(f"SQL Results: Found {sql_results_raw.get('count', 0)} records (DB query: {query_time:.3f}s)")
            else:
                logger.info("SQL Results: No matching template found")
            
            # If SQL found nothing, fallback to PDF
            if not sql_results_raw.get('success'):
                logger.info("Fallback: Searching PDF Manual...")
                tools_used.append('pdf_fallback')
                pdf_chunks = self.retrieval_service.search(query, db, top_k, document_id)
                logger.info(f"PDF Results: Found {len(pdf_chunks)} chunks")
        
        elif query_type == 'how_to' or query_type == 'explanation':
            logger.info(f"Decision: {query_type.upper()} -> Using PDF Manual Only")
            # Use PDF only
            tools_used.append('pdf')
            logger.info("Searching PDF Manual...")
            pdf_chunks = self.retrieval_service.search(query, db, top_k, document_id)
            logger.info(f"PDF Results: Found {len(pdf_chunks)} chunks")
        
        elif query_type == 'hybrid':
            logger.info("Decision: HYBRID -> Using Both SQL + PDF")
            # Use both
            tools_used.extend(['sql', 'pdf'])
            logger.info("Executing SQL query...")
            sql_results_raw = self.sql_service.query(query, db)
            sql_results_text = self.format_sql_results(sql_results_raw)
            if sql_results_raw.get('success'):
                query_time = sql_results_raw.get('query_time', 0)
                if query_time < 0.1:
                    logger.info(f"SQL Results: Found {sql_results_raw.get('count', 0)} records (CACHED! {query_time:.3f}s)")
                else:
                    logger.info(f"SQL Results: Found {sql_results_raw.get('count', 0)} records (DB query: {query_time:.3f}s)")
            else:
                logger.info("SQL Results: No data")
            
            logger.info("Searching PDF Manual...")
            pdf_chunks = self.retrieval_service.search(query, db, top_k, document_id)
            logger.info(f"PDF Results: Found {len(pdf_chunks)} chunks")
        
        else:  # auto
            logger.info("Decision: AUTO -> Probing SQL then PDF")
            # Try SQL first
            tools_used.append('sql_probe')
            logger.info("Probing SQL database...")
            sql_results_raw = self.sql_service.query(query, db)
            
            if sql_results_raw.get('success'):
                sql_results_text = self.format_sql_results(sql_results_raw)
                logger.info(f"SQL Probe: Success! Found {sql_results_raw.get('count', 0)} records")
            else:
                # Fallback to PDF
                logger.info("SQL Probe: No results, adding PDF fallback")
                tools_used.append('pdf_fallback')
            
            logger.info("Searching PDF Manual...")
            pdf_chunks = self.retrieval_service.search(query, db, top_k, document_id)
            logger.info(f"PDF Results: Found {len(pdf_chunks)} chunks")
        
        # Step 3: Generate response with LLM
        if not pdf_chunks and not sql_results_text:
            return {
                "answer": "I couldn't find any relevant information to answer your question.",
                "sources": [],
                "tools_used": tools_used,
                "query_type": query_type,
                "model": self.model
            }
        
        # Create prompt
        prompt = self.create_hybrid_prompt(query, pdf_chunks, sql_results_text)
        prompt_length = len(prompt)
        prompt_words = len(prompt.split())
        
        # Generate response
        logger.info(f"Generating LLM response (prompt: {prompt_words} words, {prompt_length} chars)...")
        llm_start = time.time()
        try:
            response = ollama.chat(
                model=self.model,
                messages=[{"role": "user", "content": prompt}]
            )
            answer = response['message']['content']
            llm_time = time.time() - llm_start
            logger.info(f"LLM Response generated successfully ({llm_time:.2f}s)")
        except Exception as e:
            logger.error(f"Error generating LLM response: {str(e)}")
            return {
                "answer": f"Error generating response: {str(e)}",
                "sources": [],
                "tools_used": tools_used,
                "query_type": query_type,
                "error": str(e)
            }
        
        # Step 4: Prepare sources
        sources = []
        
        # Add PDF sources
        for chunk in pdf_chunks[:3]:  # Top 3
            sources.append({
                "type": "pdf",
                "document_title": chunk["document_title"],
                "page": chunk["page"],
                "similarity": chunk["similarity"]
            })
        
        # Add SQL source if used
        if sql_results_raw and sql_results_raw.get('success'):
            sources.append({
                "type": "database",
                "description": sql_results_raw.get('description', 'Database query'),
                "template": sql_results_raw.get('template', 'unknown')
            })
        
        result = {
            "answer": answer,
            "sources": sources,
            "tools_used": tools_used,
            "query_type": query_type,
            "model": self.model,
            "chunks_used": len(pdf_chunks),
            "sql_results_count": sql_results_raw.get('count', 0) if sql_results_raw else 0
        }
        
        logger.info(f"Final Summary:")
        logger.info(f"  - Tools Used: {', '.join(tools_used)}")
        logger.info(f"  - PDF Chunks: {len(pdf_chunks)}")
        logger.info(f"  - SQL Records: {sql_results_raw.get('count', 0) if sql_results_raw else 0}")
        logger.info(f"  - Sources: {len(sources)}")
        logger.info(f"{'='*60}\n")
        
        return result


# Global instance
_agent_service = None


def get_agent_service() -> AgentService:
    """Get or create the global agent service instance."""
    global _agent_service
    if _agent_service is None:
        _agent_service = AgentService()
    return _agent_service

