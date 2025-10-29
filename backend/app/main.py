from fastapi import FastAPI, HTTPException, Depends, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer
import uvicorn
import asyncio
from contextlib import asynccontextmanager

from app.core.config import settings
from app.core.logging import setup_logging, logger
from app.api.routes import query, analytics, smartsheet
from app.services.query_router import QueryRouter
from app.services.vector_store import VectorStoreService
from app.services.smartsheet_service import SmartsheetService
from app.core.websocket_manager import WebSocketManager

# Setup logging
setup_logging()

# WebSocket manager for real-time updates
websocket_manager = WebSocketManager()

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    logger.info("Starting Safety Agent RAG + Analytics System")
    
    # Initialize database
    try:
        from app.core.database import DatabaseManager, check_connection
        
        logger.info("Checking database connection...")
        if not check_connection():
            logger.error("Database connection failed - check your configuration")
            raise Exception("Database connection failed")
        
        # Initialize database tables if needed
        try:
            DatabaseManager.init_db()
            logger.info("Database initialized successfully")
        except Exception as e:
            logger.warning(f"Database initialization skipped (may already exist): {e}")
        
    except Exception as e:
        logger.error(f"Database setup failed: {e}")
        raise
    
    # Initialize services
    try:
        # Initialize vector store
        vector_service = VectorStoreService()
        await vector_service.initialize()
        
        # Initialize Smartsheet service
        smartsheet_service = SmartsheetService()
        await smartsheet_service.initialize()
        
        # Store services in app state
        app.state.vector_service = vector_service
        app.state.smartsheet_service = smartsheet_service
        app.state.query_router = QueryRouter(vector_service)
        app.state.websocket_manager = websocket_manager
        
        logger.info("All services initialized successfully")
        
    except Exception as e:
        logger.error(f"Failed to initialize services: {e}")
        raise
    
    yield
    
    # Cleanup
    logger.info("Shutting down Safety Agent system")
    if hasattr(app.state, 'vector_service'):
        await app.state.vector_service.cleanup()

# Create FastAPI app with lifespan
app = FastAPI(
    title="Safety Agent - RAG + Analytics System",
    description="Hybrid system combining conversational AI with precise analytics for safety data",
    version="1.0.0",
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security
security = HTTPBearer()

# Include API routes
app.include_router(query.router, prefix="/api/v1/query", tags=["Query Processing"])
app.include_router(analytics.router, prefix="/api/v1/analytics", tags=["Analytics"])
app.include_router(smartsheet.router, prefix="/api/v1/smartsheet", tags=["Smartsheet Integration"])

@app.get("/")
async def root():
    """Root endpoint with system status"""
    return {
        "message": "Safety Agent RAG + Analytics System",
        "version": "1.0.0",
        "status": "active",
        "capabilities": [
            "conversational_queries",
            "analytical_processing",
            "real_time_sync",
            "hybrid_routing"
        ]
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    try:
        # Check services
        services_status = {
            "vector_store": hasattr(app.state, 'vector_service') and app.state.vector_service.is_healthy(),
            "smartsheet": hasattr(app.state, 'smartsheet_service') and app.state.smartsheet_service.is_healthy(),
            "query_router": hasattr(app.state, 'query_router')
        }
        
        all_healthy = all(services_status.values())
        
        return {
            "status": "healthy" if all_healthy else "degraded",
            "services": services_status,
            "timestamp": asyncio.get_event_loop().time()
        }
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(status_code=503, detail="Service unavailable")

@app.websocket("/ws/{client_id}")
async def websocket_endpoint(websocket: WebSocket, client_id: str):
    """WebSocket endpoint for real-time updates"""
    await websocket_manager.connect(websocket, client_id)
    try:
        while True:
            # Keep connection alive and handle incoming messages
            data = await websocket.receive_text()
            logger.info(f"Received WebSocket message from {client_id}: {data}")
            
            # Echo back for now - extend for real-time query processing
            await websocket_manager.send_personal_message(f"Echo: {data}", client_id)
            
    except WebSocketDisconnect:
        websocket_manager.disconnect(client_id)
        logger.info(f"WebSocket client {client_id} disconnected")

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level="info"
    )