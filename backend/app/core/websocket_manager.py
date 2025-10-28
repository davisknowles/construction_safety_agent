from fastapi import WebSocket
from typing import Dict, List
import json
from app.core.logging import logger

class WebSocketManager:
    """Manages WebSocket connections for real-time updates"""
    
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}
    
    async def connect(self, websocket: WebSocket, client_id: str):
        """Accept and store WebSocket connection"""
        await websocket.accept()
        self.active_connections[client_id] = websocket
        logger.info(f"WebSocket connection established for client: {client_id}")
        
        # Send welcome message
        await self.send_personal_message({
            "type": "connection_established",
            "message": "Connected to Safety Agent real-time updates",
            "client_id": client_id
        }, client_id)
    
    def disconnect(self, client_id: str):
        """Remove WebSocket connection"""
        if client_id in self.active_connections:
            del self.active_connections[client_id]
            logger.info(f"WebSocket connection closed for client: {client_id}")
    
    async def send_personal_message(self, message: dict, client_id: str):
        """Send message to specific client"""
        if client_id in self.active_connections:
            try:
                websocket = self.active_connections[client_id]
                await websocket.send_text(json.dumps(message))
            except Exception as e:
                logger.error(f"Failed to send message to {client_id}: {e}")
                self.disconnect(client_id)
    
    async def broadcast(self, message: dict):
        """Broadcast message to all connected clients"""
        disconnected_clients = []
        
        for client_id, websocket in self.active_connections.items():
            try:
                await websocket.send_text(json.dumps(message))
            except Exception as e:
                logger.error(f"Failed to broadcast to {client_id}: {e}")
                disconnected_clients.append(client_id)
        
        # Clean up disconnected clients
        for client_id in disconnected_clients:
            self.disconnect(client_id)
    
    async def send_query_update(self, query_id: str, status: str, result: dict = None):
        """Send query processing updates"""
        message = {
            "type": "query_update",
            "query_id": query_id,
            "status": status,
            "result": result,
            "timestamp": "2024-01-01T00:00:00Z"  # Replace with actual timestamp
        }
        await self.broadcast(message)
    
    async def send_data_sync_update(self, source: str, status: str, details: dict = None):
        """Send data synchronization updates"""
        message = {
            "type": "data_sync",
            "source": source,
            "status": status,
            "details": details or {},
            "timestamp": "2024-01-01T00:00:00Z"  # Replace with actual timestamp
        }
        await self.broadcast(message)
    
    def get_connected_clients(self) -> List[str]:
        """Get list of connected client IDs"""
        return list(self.active_connections.keys())
    
    def is_client_connected(self, client_id: str) -> bool:
        """Check if client is connected"""
        return client_id in self.active_connections