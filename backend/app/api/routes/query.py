from fastapi import APIRouter, HTTPException, Depends, Request
from pydantic import BaseModel
from typing import Dict, List, Optional, Any
import asyncio

from app.core.logging import logger
from app.services.query_router import QueryRouter

router = APIRouter()

class QueryRequest(BaseModel):
    """Query request model"""
    query: str
    context: Optional[Dict[str, Any]] = None
    user_id: Optional[str] = None
    session_id: Optional[str] = None

class QueryResponse(BaseModel):
    """Query response model"""
    query: str
    query_type: str
    engine_used: str
    result: Dict[str, Any]
    metadata: Dict[str, Any]
    processing_time: float
    confidence: float

@router.post("/process", response_model=QueryResponse)
async def process_query(request: QueryRequest, app_request: Request):
    """Process a hybrid query using RAG + Analytics"""
    try:
        logger.info(f"Processing query: {request.query}")
        
        # Get query router from app state
        query_router: QueryRouter = app_request.app.state.query_router
        
        # Process the query
        result = await query_router.process_query(
            query=request.query,
            user_context=request.context
        )
        
        return QueryResponse(**result.dict())
        
    except Exception as e:
        logger.error(f"Query processing failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/intent/{query}")
async def analyze_intent(query: str, app_request: Request):
    """Analyze query intent without processing"""
    try:
        query_router: QueryRouter = app_request.app.state.query_router
        intent = await query_router.analyze_query_intent(query)
        
        return {
            "query": query,
            "intent_analysis": intent.dict()
        }
        
    except Exception as e:
        logger.error(f"Intent analysis failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/examples")
async def get_query_examples():
    """Get example queries for both RAG and Analytics"""
    return {
        "conversational_queries": [
            "What were the main safety concerns raised in Q3?",
            "Summarize the incident reports from the manufacturing department",
            "What recommendations were made for improving workplace safety?",
            "Tell me about recent near-miss incidents",
            "What are the common causes of safety violations?"
        ],
        "analytical_queries": [
            "Calculate the average incident resolution time by department",
            "Show monthly safety metrics trends for the past year",
            "What's the correlation between training hours and incident rates?",
            "Compare incident rates between manufacturing and maintenance",
            "Calculate total safety training hours by quarter"
        ],
        "hybrid_queries": [
            "What are the trends in manufacturing incidents and what caused them?",
            "Show me incident statistics and explain the main risk factors",
            "Calculate department safety scores and summarize improvement areas"
        ]
    }

@router.get("/health")
async def query_service_health(app_request: Request):
    """Check query service health"""
    try:
        query_router: QueryRouter = app_request.app.state.query_router
        
        # Check if services are available
        vector_healthy = query_router.vector_service.is_healthy()
        analytics_healthy = hasattr(query_router, 'analytics_engine')
        
        return {
            "status": "healthy" if vector_healthy and analytics_healthy else "degraded",
            "services": {
                "vector_store": vector_healthy,
                "analytics_engine": analytics_healthy,
                "query_router": True
            }
        }
        
    except Exception as e:
        logger.error(f"Query service health check failed: {e}")
        raise HTTPException(status_code=503, detail="Service unavailable")