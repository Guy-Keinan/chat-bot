"""
Chat API V2 - Multi-Agent System
New chat endpoints using the Orchestrator
"""
import logging
import time
import json
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional, Union

from app.core.database import get_db
from app.services.chat_service_v2 import get_chat_service_v2


# Configure logger
logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

router = APIRouter(prefix="/api/v2/chat", tags=["chat-v2"])


class ChatRequest(BaseModel):
    """Chat request model."""
    message: str
    document_id: Optional[int] = None
    top_k: int = 3


class PDFSource(BaseModel):
    """PDF source citation model."""
    type: str = "pdf"
    document_title: str
    page: int
    similarity: float


class DatabaseSource(BaseModel):
    """Database source citation model."""
    type: str = "database"
    description: str
    template: str


class ChatResponse(BaseModel):
    """Chat response model."""
    answer: str
    sources: List[Union[PDFSource, DatabaseSource]]
    model: str
    chunks_used: int = 0
    tools_used: Optional[List[str]] = []
    query_type: Optional[str] = None
    sql_results_count: Optional[int] = 0


@router.post("", response_model=ChatResponse)
async def chat_v2(
    request: ChatRequest,
    db: Session = Depends(get_db)
) -> ChatResponse:
    """
    Chat with the V2 Multi-Agent AI system.
    
    Uses the new Orchestrator with multiple specialized agents:
    - Research Agent: Searches PDF documents
    - SQL Agent: Queries structured data
    
    The orchestrator automatically:
    1. Determines which agents are needed
    2. Runs agents in parallel
    3. Aggregates responses into a cohesive answer
    
    Args:
        request: Chat request with user message
        db: Database session
        
    Returns:
        AI-generated response with sources and metadata
    """
    start_time = time.time()
    logger.info(f"\n{'🤖'*30}")
    logger.info(f"V2 CHAT REQUEST RECEIVED")
    logger.info(f"User Message: {request.message}")
    logger.info(f"{'🤖'*30}\n")
    
    if not request.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")
    
    try:
        # Get V2 chat service
        chat_service = get_chat_service_v2()
        
        # Process query through orchestrator
        result = await chat_service.process_query(
            query=request.message,
            db=db,
            document_id=request.document_id,
            top_k=request.top_k
        )
        
        # Check for errors
        if "error" in result:
            raise HTTPException(status_code=500, detail=result["error"])
        
        # Calculate total time
        end_time = time.time()
        total_time = end_time - start_time
        
        logger.info(f"\n{'✅'*30}")
        logger.info(f"V2 CHAT REQUEST COMPLETED")
        logger.info(f"Total Response Time: {total_time:.2f} seconds ({total_time*1000:.0f}ms)")
        logger.info(f"Agents Used: {', '.join(result.get('tools_used', []))}")
        logger.info(f"{'✅'*30}\n")
        
        return ChatResponse(**result)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"V2 Chat error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/stream")
async def chat_stream_v2(
    request: ChatRequest,
    db: Session = Depends(get_db)
):
    """
    Stream chat responses from V2 Multi-Agent System.
    
    Returns tokens/chunks as they're generated, providing
    real-time feedback to the user.
    
    Format: Server-Sent Events (SSE)
    Each line: data: {JSON}\n\n
    
    Message types:
    - metadata: Agents used, status updates
    - sources: Retrieved sources (PDF chunks, SQL results)
    - content: Generated text
    - done: End of stream
    - error: Error occurred
    """
    start_time = time.time()
    logger.info(f"\n{'🌊'*30}")
    logger.info(f"V2 STREAMING CHAT REQUEST")
    logger.info(f"User Message: {request.message}")
    logger.info(f"{'🌊'*30}\n")
    
    if not request.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")
    
    async def generate():
        """Generator function for streaming response."""
        first_content_sent = False
        first_content_time = None
        
        try:
            # Get V2 chat service
            chat_service = get_chat_service_v2()
            
            # Stream through orchestrator
            async for chunk in chat_service.process_query_stream(
                query=request.message,
                db=db,
                document_id=request.document_id,
                top_k=request.top_k
            ):
                # Track time to first content
                if chunk.get('type') == 'content' and not first_content_sent:
                    first_content_time = time.time() - start_time
                    first_content_sent = True
                    logger.info(f"⚡ Time to First Content: {first_content_time:.2f}s")
                
                # Send as SSE format
                yield f"data: {json.dumps(chunk)}\n\n"
            
            # Log completion
            end_time = time.time()
            total_time = end_time - start_time
            logger.info(f"\n{'✅'*30}")
            logger.info(f"V2 STREAMING CHAT COMPLETED")
            if first_content_time:
                logger.info(f"Time to First Token: {first_content_time:.2f}s")
            logger.info(f"Total Stream Time: {total_time:.2f} seconds")
            logger.info(f"{'✅'*30}\n")
            
        except Exception as e:
            logger.error(f"V2 Streaming error: {str(e)}")
            error_chunk = {
                "type": "error",
                "error": str(e)
            }
            yield f"data: {json.dumps(error_chunk)}\n\n"
    
    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )


@router.get("/status")
async def get_v2_status():
    """
    Get V2 Chat system status.
    
    Returns:
        Status of orchestrator and all agents
    """
    try:
        chat_service = get_chat_service_v2()
        status = chat_service.get_status()
        
        return {
            "status": "operational",
            "version": "2.0",
            "system": status
        }
        
    except Exception as e:
        logger.error(f"Error getting V2 status: {e}")
        return {
            "status": "error",
            "error": str(e)
        }

