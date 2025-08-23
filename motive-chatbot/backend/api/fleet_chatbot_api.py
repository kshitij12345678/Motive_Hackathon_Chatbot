"""
FastAPI Backend for Complete Fleet Management Chatbot
Single endpoint for multi-turn conversation with all advanced features
"""

import os
import json
import asyncio
import logging
from typing import Dict, Any, Optional
from datetime import datetime

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import uvicorn

# Import our enhanced simple query divider system
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from simple_query_divider import SimpleQueryDivider

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Motive Fleet Management Chatbot API",
    description="Complete multi-turn conversational AI for fleet management with Knowledge Graph, RAG, and advanced features",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global chatbot instance
chatbot_instance = None

# Pydantic models for API
class ChatRequest(BaseModel):
    """Request model for chat endpoint"""
    query: str = Field(..., description="User's query", min_length=1, max_length=2000)
    session_id: Optional[str] = Field(None, description="Session ID for conversation continuity")
    user_id: Optional[str] = Field("default", description="User identifier")
    
    class Config:
        json_schema_extra = {
            "example": {
                "query": "What are the ELD compliance requirements for our fleet?",
                "session_id": "optional-session-id",
                "user_id": "user123"
            }
        }

class ChatResponse(BaseModel):
    """Response model for chat endpoint"""
    session_id: str = Field(..., description="Session ID for conversation tracking")
    response: str = Field(..., description="Chatbot's response")
    confidence: float = Field(..., description="Confidence score (0-1)")
    persona: str = Field(..., description="Detected persona type")
    query_type: str = Field(..., description="Type of query processed")
    entities_found: list = Field(..., description="Entities extracted from query")
    rag_sources: int = Field(..., description="Number of RAG sources used")
    kg_relationships: int = Field(..., description="Number of knowledge graph relationships used")
    conversation_turns: int = Field(..., description="Total turns in this conversation")
    processing_metadata: Dict[str, Any] = Field(..., description="Additional processing information")
    timestamp: str = Field(..., description="Response timestamp")
    
    class Config:
        json_schema_extra = {
            "example": {
                "session_id": "abc123",
                "response": "ELD (Electronic Logging Device) compliance requires...",
                "confidence": 0.92,
                "persona": "compliance_officer",
                "query_type": "complex",
                "entities_found": ["ELD", "compliance", "fleet"],
                "rag_sources": 5,
                "kg_relationships": 12,
                "conversation_turns": 1,
                "processing_metadata": {
                    "model_used": "claude",
                    "complexity_score": 7,
                    "response_variants": 2,
                    "timestamp": "2025-08-23T10:30:00"
                },
                "timestamp": "2025-08-23T10:30:00.123456"
            }
        }

class SessionSummaryResponse(BaseModel):
    """Response model for session summary"""
    session_id: str
    user_id: str
    total_turns: int
    created_at: str
    last_activity: str
    personas_used: list
    avg_confidence: float
    conversation_history: list

class HealthResponse(BaseModel):
    """Health check response model"""
    status: str = Field(..., description="Service status")
    timestamp: str = Field(..., description="Current timestamp")
    version: str = Field(..., description="API version")
    components: Dict[str, str] = Field(..., description="Component statuses")

# Startup event
@app.on_event("startup")
async def startup_event():
    """Initialize enhanced simple query divider on startup"""
    global chatbot_instance
    
    try:
        logger.info("🚀 Starting Enhanced Motive Fleet Chatbot API...")
        
        # Load environment variables
        from dotenv import load_dotenv
        load_dotenv()
        
        # Check if Gemini API key is available
        gemini_api_key = os.getenv('GEMINI_API_KEY')
        
        if not gemini_api_key:
            logger.warning("⚠️ GEMINI_API_KEY not found in environment")
            raise Exception("GEMINI_API_KEY required for enhanced system")
        
        logger.info("🔑 Gemini API key found, initializing enhanced system...")
        
        # Initialize the enhanced simple query divider
        chatbot_instance = SimpleQueryDivider()
        logger.info("✅ Enhanced Simple Query Divider initialized successfully")
        logger.info("🎯 System ready with: RAG + KG + Gemini 2.0 Flash + Perfect Answer Selection")
        
    except Exception as e:
        logger.error(f"❌ Failed to initialize enhanced chatbot: {e}")
        raise

# Health check endpoint
@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    
    components = {
        "chatbot": "healthy" if chatbot_instance else "unhealthy",
        "llm_service": "healthy" if chatbot_instance and chatbot_instance.llm_service else "unhealthy",
        "knowledge_graph": "healthy" if chatbot_instance and chatbot_instance.knowledge_graph.graph.number_of_nodes() > 0 else "unhealthy",
        "rag_system": "healthy" if chatbot_instance and len(chatbot_instance.rag_system.documents) > 0 else "unhealthy"
    }
    
    overall_status = "healthy" if all(status == "healthy" for status in components.values()) else "unhealthy"
    
    return HealthResponse(
        status=overall_status,
        timestamp=datetime.now().isoformat(),
        version="1.0.0",
        components=components
    )

# Main chat endpoint
@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Main chat endpoint with complete multi-turn conversation support
    
    Features:
    - 🧠 LLM-powered query decomposition
    - 📚 RAG + Knowledge Graph hybrid retrieval
    - 👤 Dynamic Persona Selection
    - 📊 Confidence Scoring
    - 🌐 Multi-hop Reasoning
    - 🔄 Conversational Memory
    - 🎯 Multiple response generation and selection
    """
    
    if not chatbot_instance:
        raise HTTPException(status_code=503, detail="Chatbot service not available")
    
    try:
        # Generate session ID if not provided
        session_id = request.session_id or f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        # Process the query through enhanced simple query divider WITH session support
        result = chatbot_instance.process_query(request.query, session_id=session_id)
        
        # Extract perfect answer details
        perfect_answer = result.get('perfect_answer', {})
        final_answer = perfect_answer.get('final_answer', 'Sorry, I could not process your query.')
        confidence_str = perfect_answer.get('confidence', 'low')
        
        # Convert confidence to float
        confidence_map = {'high': 0.9, 'medium': 0.7, 'low': 0.5}
        confidence = confidence_map.get(confidence_str, 0.5)
        
        # Format response for API
        api_response = {
            'session_id': session_id,
            'response': final_answer,
            'confidence': confidence,
            'persona': result.get('persona', 'unknown'),
            'query_type': 'enhanced_pipeline',
            'entities_found': result.get('kg_results', {}).get('entities_found', [])[:10],
            'rag_sources': result.get('rag_results', {}).get('total_documents', 0),
            'kg_relationships': len(result.get('kg_results', {}).get('relationships', [])),
            'conversation_turns': 1,
            'processing_metadata': {
                'model_used': 'gemini-2.0-flash',
                'total_variants': result.get('total_variants', 0),
                'selected_variants': perfect_answer.get('selected_variants', 'unknown'),
                'reasoning': perfect_answer.get('reasoning', 'No reasoning provided'),
                'search_used': perfect_answer.get('search_used', 'false'),
                'subqueries': result.get('subqueries', []),
                'timestamp': datetime.now().isoformat()
            },
            'timestamp': datetime.now().isoformat()
        }
        
        # Handle errors in processing
        if 'error' in result:
            logger.error(f"Processing error: {result['error']}")
            api_response['response'] = f"Error processing query: {result['error']}"
            api_response['confidence'] = 0.1
        
        # Format response
        response = ChatResponse(**api_response)
        
        logger.info(f"✅ Enhanced query processed successfully - Session: {session_id}, Confidence: {confidence:.2f}")
        logger.info(f"🎯 Perfect Answer: {final_answer[:100]}...")
        return response
        
    except Exception as e:
        logger.error(f"❌ Error in chat endpoint: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

# Session summary endpoint
@app.get("/session/{session_id}/summary", response_model=SessionSummaryResponse)
async def get_session_summary(session_id: str):
    """Get summary of a conversation session"""
    
    if not chatbot_instance:
        raise HTTPException(status_code=503, detail="Chatbot service not available")
    
    try:
        summary = chatbot_instance.get_session_summary(session_id)
        
        if 'error' in summary:
            raise HTTPException(status_code=404, detail=summary['error'])
        
        return SessionSummaryResponse(**summary)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error getting session summary: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

# Session cleanup endpoint
@app.post("/sessions/cleanup")
async def cleanup_sessions():
    """Clean up expired conversation sessions"""
    
    if not chatbot_instance:
        raise HTTPException(status_code=503, detail="Chatbot service not available")
    
    try:
        chatbot_instance.cleanup_sessions()
        return {"message": "Session cleanup completed successfully"}
        
    except Exception as e:
        logger.error(f"❌ Error during session cleanup: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

# System stats endpoint
@app.get("/stats")
async def get_system_stats():
    """Get system statistics"""
    
    if not chatbot_instance:
        raise HTTPException(status_code=503, detail="Chatbot service not available")
    
    try:
        stats = {
            "knowledge_graph": {
                "nodes": chatbot_instance.knowledge_graph.graph.number_of_nodes(),
                "edges": chatbot_instance.knowledge_graph.graph.number_of_edges()
            },
            "rag_system": {
                "documents": len(chatbot_instance.rag_system.documents)
            },
            "conversation_memory": {
                "active_sessions": len(chatbot_instance.conversation_memory.sessions)
            },
            "timestamp": datetime.now().isoformat()
        }
        
        return stats
        
    except Exception as e:
        logger.error(f"❌ Error getting system stats: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

# Test endpoint for development
@app.post("/test")
async def test_system():
    """Test endpoint to verify system functionality"""
    
    if not chatbot_instance:
        raise HTTPException(status_code=503, detail="Chatbot service not available")
    
    test_query = "What are the basic ELD compliance requirements?"
    
    try:
        result = await chatbot_instance.process_query(test_query)
        
        return {
            "test_query": test_query,
            "response_preview": result['response'][:200] + "...",
            "confidence": result['confidence'],
            "persona": result['persona'],
            "system_status": "operational"
        }
        
    except Exception as e:
        logger.error(f"❌ Test failed: {e}")
        raise HTTPException(status_code=500, detail=f"Test failed: {str(e)}")

# Root endpoint
@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "service": "Motive Fleet Management Chatbot API",
        "version": "1.0.0",
        "description": "Complete multi-turn conversational AI with Knowledge Graph and RAG",
        "features": [
            "LLM-powered query decomposition",
            "RAG + Knowledge Graph hybrid retrieval",
            "Dynamic Persona Selection",
            "Confidence Scoring",
            "Multi-hop Reasoning",
            "Conversational Memory"
        ],
        "endpoints": {
            "chat": "/chat",
            "health": "/health",
            "session_summary": "/session/{session_id}/summary",
            "cleanup": "/sessions/cleanup",
            "stats": "/stats",
            "test": "/test"
        },
        "timestamp": datetime.now().isoformat()
    }

# Run server
if __name__ == "__main__":
    uvicorn.run(
        "fleet_chatbot_api:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
