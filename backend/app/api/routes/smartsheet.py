from fastapi import APIRouter, HTTPException, Depends, Request
from pydantic import BaseModel
from typing import Dict, List, Optional, Any
import asyncio

from app.core.logging import logger
from app.services.smartsheet_service import SmartsheetService

router = APIRouter()

class SyncRequest(BaseModel):
    """Smartsheet sync request"""
    sheet_ids: Optional[List[str]] = None
    force_full_sync: bool = False

class WebhookEvent(BaseModel):
    """Smartsheet webhook event"""
    challenge: Optional[str] = None
    events: Optional[List[Dict[str, Any]]] = None

@router.post("/sync")
async def sync_smartsheet_data(request: SyncRequest, app_request: Request):
    """Manually trigger Smartsheet data synchronization"""
    try:
        logger.info("Manual Smartsheet sync triggered")
        
        smartsheet_service: SmartsheetService = app_request.app.state.smartsheet_service
        
        result = await smartsheet_service.sync_data(
            sheet_ids=request.sheet_ids,
            force_full=request.force_full_sync
        )
        
        return {
            "status": "success",
            "sync_result": result,
            "timestamp": "2024-01-01T00:00:00Z"  # Replace with actual timestamp
        }
        
    except Exception as e:
        logger.error(f"Smartsheet sync failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/sheets")
async def list_available_sheets(app_request: Request):
    """List available Smartsheet sheets"""
    try:
        smartsheet_service: SmartsheetService = app_request.app.state.smartsheet_service
        sheets = await smartsheet_service.list_sheets()
        
        return {
            "sheets": sheets,
            "total_count": len(sheets)
        }
        
    except Exception as e:
        logger.error(f"Failed to list Smartsheet sheets: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/sheets/{sheet_id}/info")
async def get_sheet_info(sheet_id: str, app_request: Request):
    """Get information about a specific sheet"""
    try:
        smartsheet_service: SmartsheetService = app_request.app.state.smartsheet_service
        sheet_info = await smartsheet_service.get_sheet_info(sheet_id)
        
        return sheet_info
        
    except Exception as e:
        logger.error(f"Failed to get sheet info: {e}")
        raise HTTPException(status_code=404, detail="Sheet not found")

@router.get("/sync-status")
async def get_sync_status(app_request: Request):
    """Get current synchronization status"""
    try:
        smartsheet_service: SmartsheetService = app_request.app.state.smartsheet_service
        status = await smartsheet_service.get_sync_status()
        
        return status
        
    except Exception as e:
        logger.error(f"Failed to get sync status: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/webhook")
async def handle_webhook(event: WebhookEvent, app_request: Request):
    """Handle Smartsheet webhook events"""
    try:
        # Handle challenge response for webhook verification
        if event.challenge:
            logger.info("Webhook challenge received")
            return {"challenge": event.challenge}
        
        if event.events:
            logger.info(f"Processing {len(event.events)} webhook events")
            
            smartsheet_service: SmartsheetService = app_request.app.state.smartsheet_service
            
            # Process events
            for webhook_event in event.events:
                await smartsheet_service.process_webhook_event(webhook_event)
            
            # Notify WebSocket clients of data changes
            websocket_manager = app_request.app.state.websocket_manager
            await websocket_manager.send_data_sync_update(
                source="smartsheet",
                status="updated",
                details={"events_processed": len(event.events)}
            )
        
        return {"status": "processed"}
        
    except Exception as e:
        logger.error(f"Webhook processing failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/data-mapping")
async def get_data_mapping():
    """Get current data mapping configuration"""
    return {
        "sheet_mappings": [
            {
                "sheet_name": "Safety Incidents",
                "columns": {
                    "Incident ID": "incident_id",
                    "Date Reported": "reported_date",
                    "Department": "department",
                    "Incident Type": "incident_type",
                    "Severity": "severity",
                    "Status": "status",
                    "Description": "description",
                    "Resolution Notes": "resolution_notes"
                }
            },
            {
                "sheet_name": "Training Records",
                "columns": {
                    "Employee ID": "employee_id",
                    "Training Course": "course_name",
                    "Completion Date": "completion_date",
                    "Hours": "training_hours",
                    "Department": "department",
                    "Certification": "certification_type"
                }
            },
            {
                "sheet_name": "Safety Audits",
                "columns": {
                    "Audit ID": "audit_id",
                    "Audit Date": "audit_date",
                    "Department": "department",
                    "Auditor": "auditor",
                    "Score": "compliance_score",
                    "Findings": "findings",
                    "Action Items": "action_items"
                }
            }
        ],
        "sync_frequency": "5 minutes",
        "last_sync": "2024-01-01T00:00:00Z"
    }

@router.get("/health")
async def smartsheet_health(app_request: Request):
    """Check Smartsheet service health"""
    try:
        smartsheet_service: SmartsheetService = app_request.app.state.smartsheet_service
        
        health_status = smartsheet_service.is_healthy()
        
        return {
            "status": "healthy" if health_status else "unhealthy",
            "api_connection": health_status,
            "last_successful_sync": "2024-01-01T00:00:00Z",  # Replace with actual
            "configured_sheets": 3  # Replace with actual count
        }
        
    except Exception as e:
        logger.error(f"Smartsheet health check failed: {e}")
        return {
            "status": "unhealthy",
            "error": str(e)
        }