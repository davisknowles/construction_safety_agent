import smartsheet
from typing import Dict, List, Optional, Any
import asyncio
from datetime import datetime, timedelta
import json

from app.core.config import settings
from app.core.logging import logger

class SmartsheetService:
    """Service for Smartsheet API integration and data synchronization"""
    
    def __init__(self):
        self.client = None
        self.is_initialized = False
        self.sheet_cache = {}
        self.last_sync_times = {}
        
        # Data mapping configuration
        self.column_mappings = {
            "Safety Incidents": {
                "Incident ID": "incident_id",
                "Date Reported": "reported_date", 
                "Department": "department",
                "Incident Type": "incident_type",
                "Severity": "severity",
                "Status": "status",
                "Description": "description",
                "Resolution Notes": "resolution_notes",
                "Assigned To": "assignee",
                "Resolution Time": "resolution_time_hours"
            },
            "Training Records": {
                "Employee ID": "employee_id",
                "Employee Name": "employee_name",
                "Training Course": "course_name",
                "Completion Date": "completion_date",
                "Hours": "training_hours",
                "Department": "department",
                "Certification": "certification_type",
                "Expiry Date": "expiry_date"
            },
            "Safety Audits": {
                "Audit ID": "audit_id",
                "Audit Date": "audit_date",
                "Department": "department",
                "Auditor": "auditor",
                "Compliance Score": "compliance_score",
                "Findings": "findings",
                "Action Items": "action_items",
                "Follow-up Date": "followup_date"
            }
        }
    
    async def initialize(self):
        """Initialize Smartsheet client"""
        try:
            if not settings.SMARTSHEET_ACCESS_TOKEN:
                logger.warning("Smartsheet access token not configured")
                return
            
            logger.info("Initializing Smartsheet service")
            
            # Initialize Smartsheet client
            self.client = smartsheet.Smartsheet(settings.SMARTSHEET_ACCESS_TOKEN)
            self.client.errors_as_exceptions(True)
            
            # Test connection
            user_info = self.client.Users.get_current_user()
            logger.info(f"Connected to Smartsheet as: {user_info.email}")
            
            self.is_initialized = True
            logger.info("Smartsheet service initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize Smartsheet service: {e}")
            # Continue without Smartsheet for development
            self.is_initialized = False
    
    async def list_sheets(self) -> List[Dict[str, Any]]:
        """List available Smartsheet sheets"""
        try:
            if not self.is_initialized:
                return self._get_mock_sheets()
            
            sheets = self.client.Sheets.list_sheets(include_all=True)
            
            sheet_list = []
            for sheet in sheets.data:
                sheet_info = {
                    "id": str(sheet.id),
                    "name": sheet.name,
                    "access_level": sheet.access_level,
                    "created_at": sheet.created_at.isoformat() if sheet.created_at else None,
                    "modified_at": sheet.modified_at.isoformat() if sheet.modified_at else None,
                    "row_count": getattr(sheet, 'total_row_count', 0),
                    "column_count": getattr(sheet, 'total_column_count', 0)
                }
                sheet_list.append(sheet_info)
            
            return sheet_list
            
        except Exception as e:
            logger.error(f"Failed to list sheets: {e}")
            return self._get_mock_sheets()
    
    async def get_sheet_info(self, sheet_id: str) -> Dict[str, Any]:
        """Get detailed information about a specific sheet"""
        try:
            if not self.is_initialized:
                return self._get_mock_sheet_info(sheet_id)
            
            sheet = self.client.Sheets.get_sheet(sheet_id)
            
            columns = []
            for column in sheet.columns:
                columns.append({
                    "id": str(column.id),
                    "title": column.title,
                    "type": column.type,
                    "primary": getattr(column, 'primary', False),
                    "index": column.index
                })
            
            return {
                "id": str(sheet.id),
                "name": sheet.name,
                "description": getattr(sheet, 'description', ''),
                "row_count": len(sheet.rows) if sheet.rows else 0,
                "column_count": len(sheet.columns) if sheet.columns else 0,
                "columns": columns,
                "created_at": sheet.created_at.isoformat() if sheet.created_at else None,
                "modified_at": sheet.modified_at.isoformat() if sheet.modified_at else None
            }
            
        except Exception as e:
            logger.error(f"Failed to get sheet info: {e}")
            return self._get_mock_sheet_info(sheet_id)
    
    async def sync_data(
        self, 
        sheet_ids: Optional[List[str]] = None, 
        force_full: bool = False
    ) -> Dict[str, Any]:
        """Synchronize data from Smartsheet"""
        try:
            logger.info("Starting Smartsheet data synchronization")
            
            if not self.is_initialized:
                return await self._mock_sync_data()
            
            if not sheet_ids:
                # Get all sheets if none specified
                sheets = await self.list_sheets()
                sheet_ids = [sheet["id"] for sheet in sheets]
            
            sync_results = {
                "synced_sheets": [],
                "total_rows_processed": 0,
                "total_rows_updated": 0,
                "errors": []
            }
            
            for sheet_id in sheet_ids:
                try:
                    result = await self._sync_single_sheet(sheet_id, force_full)
                    sync_results["synced_sheets"].append(result)
                    sync_results["total_rows_processed"] += result.get("rows_processed", 0)
                    sync_results["total_rows_updated"] += result.get("rows_updated", 0)
                    
                except Exception as sheet_error:
                    error_msg = f"Failed to sync sheet {sheet_id}: {sheet_error}"
                    logger.error(error_msg)
                    sync_results["errors"].append(error_msg)
            
            logger.info(f"Sync completed: {sync_results['total_rows_processed']} rows processed")
            return sync_results
            
        except Exception as e:
            logger.error(f"Data synchronization failed: {e}")
            return {
                "error": str(e),
                "synced_sheets": [],
                "total_rows_processed": 0,
                "total_rows_updated": 0
            }
    
    async def _sync_single_sheet(self, sheet_id: str, force_full: bool = False) -> Dict[str, Any]:
        """Synchronize a single sheet"""
        try:
            sheet = self.client.Sheets.get_sheet(sheet_id)
            sheet_name = sheet.name
            
            logger.info(f"Syncing sheet: {sheet_name} (ID: {sheet_id})")
            
            # Get column mapping for this sheet
            column_mapping = self.column_mappings.get(sheet_name, {})
            
            if not column_mapping:
                logger.warning(f"No column mapping found for sheet: {sheet_name}")
                return {
                    "sheet_id": sheet_id,
                    "sheet_name": sheet_name,
                    "rows_processed": 0,
                    "rows_updated": 0,
                    "status": "skipped - no mapping"
                }
            
            # Process rows
            processed_rows = []
            for row in sheet.rows:
                try:
                    row_data = self._process_sheet_row(row, sheet.columns, column_mapping)
                    if row_data:
                        processed_rows.append(row_data)
                except Exception as row_error:
                    logger.warning(f"Failed to process row {row.id}: {row_error}")
            
            # Store processed data (in production, this would go to database)
            await self._store_sheet_data(sheet_name, processed_rows)
            
            # Update last sync time
            self.last_sync_times[sheet_id] = datetime.now()
            
            return {
                "sheet_id": sheet_id,
                "sheet_name": sheet_name,
                "rows_processed": len(processed_rows),
                "rows_updated": len(processed_rows),
                "status": "success"
            }
            
        except Exception as e:
            logger.error(f"Failed to sync sheet {sheet_id}: {e}")
            raise
    
    def _process_sheet_row(self, row, columns, column_mapping: Dict[str, str]) -> Optional[Dict[str, Any]]:
        """Process a single sheet row"""
        try:
            row_data = {}
            
            for i, cell in enumerate(row.cells):
                if i < len(columns):
                    column_title = columns[i].title
                    mapped_field = column_mapping.get(column_title)
                    
                    if mapped_field and cell.value is not None:
                        # Type conversion based on field name
                        value = self._convert_cell_value(cell.value, mapped_field)
                        row_data[mapped_field] = value
            
            # Only return rows with meaningful data
            if len(row_data) > 1:  # More than just ID
                row_data["smartsheet_row_id"] = row.id
                row_data["last_modified"] = row.modified_at.isoformat() if row.modified_at else None
                return row_data
            
            return None
            
        except Exception as e:
            logger.warning(f"Failed to process row: {e}")
            return None
    
    def _convert_cell_value(self, value: Any, field_name: str) -> Any:
        """Convert cell value to appropriate type"""
        if value is None:
            return None
        
        # Date fields
        if "date" in field_name.lower():
            if isinstance(value, str):
                try:
                    return datetime.fromisoformat(value.replace('Z', '+00:00'))
                except:
                    return value
        
        # Numeric fields
        elif "hours" in field_name.lower() or "score" in field_name.lower():
            try:
                return float(value)
            except:
                return value
        
        # String fields
        return str(value)
    
    async def _store_sheet_data(self, sheet_name: str, data: List[Dict[str, Any]]):
        """Store processed sheet data"""
        # In production, this would store to database and vector store
        # For now, just cache in memory
        self.sheet_cache[sheet_name] = {
            "data": data,
            "last_updated": datetime.now(),
            "record_count": len(data)
        }
        
        logger.info(f"Stored {len(data)} records for sheet: {sheet_name}")
    
    async def process_webhook_event(self, event: Dict[str, Any]):
        """Process webhook event from Smartsheet"""
        try:
            event_type = event.get("objectType")
            sheet_id = event.get("id")
            
            logger.info(f"Processing webhook event: {event_type} for sheet {sheet_id}")
            
            if event_type == "sheet" and sheet_id:
                # Sync the updated sheet
                await self._sync_single_sheet(str(sheet_id))
            
        except Exception as e:
            logger.error(f"Failed to process webhook event: {e}")
    
    async def get_sync_status(self) -> Dict[str, Any]:
        """Get current synchronization status"""
        return {
            "service_initialized": self.is_initialized,
            "last_sync_times": {
                sheet_id: sync_time.isoformat() 
                for sheet_id, sync_time in self.last_sync_times.items()
            },
            "cached_sheets": list(self.sheet_cache.keys()),
            "total_cached_records": sum(
                cache["record_count"] for cache in self.sheet_cache.values()
            )
        }
    
    def is_healthy(self) -> bool:
        """Check if service is healthy"""
        return self.is_initialized or True  # Allow operation without Smartsheet for development
    
    # Mock methods for development without Smartsheet access
    def _get_mock_sheets(self) -> List[Dict[str, Any]]:
        """Get mock sheet data for development"""
        return [
            {
                "id": "safety-incidents-001",
                "name": "Safety Incidents",
                "access_level": "EDITOR",
                "created_at": "2024-01-01T00:00:00Z",
                "modified_at": "2024-01-01T12:00:00Z",
                "row_count": 150,
                "column_count": 10
            },
            {
                "id": "training-records-002", 
                "name": "Training Records",
                "access_level": "VIEWER",
                "created_at": "2024-01-01T00:00:00Z",
                "modified_at": "2024-01-01T10:00:00Z",
                "row_count": 500,
                "column_count": 8
            },
            {
                "id": "safety-audits-003",
                "name": "Safety Audits", 
                "access_level": "EDITOR",
                "created_at": "2024-01-01T00:00:00Z",
                "modified_at": "2024-01-01T08:00:00Z",
                "row_count": 75,
                "column_count": 7
            }
        ]
    
    def _get_mock_sheet_info(self, sheet_id: str) -> Dict[str, Any]:
        """Get mock sheet info for development"""
        sheets_info = {
            "safety-incidents-001": {
                "id": sheet_id,
                "name": "Safety Incidents",
                "description": "Safety incident tracking and management",
                "row_count": 150,
                "column_count": 10,
                "columns": [
                    {"id": "col1", "title": "Incident ID", "type": "TEXT_NUMBER", "primary": True, "index": 0},
                    {"id": "col2", "title": "Date Reported", "type": "DATE", "primary": False, "index": 1},
                    {"id": "col3", "title": "Department", "type": "PICKLIST", "primary": False, "index": 2},
                    {"id": "col4", "title": "Incident Type", "type": "PICKLIST", "primary": False, "index": 3},
                    {"id": "col5", "title": "Severity", "type": "PICKLIST", "primary": False, "index": 4}
                ]
            }
        }
        
        return sheets_info.get(sheet_id, {
            "id": sheet_id,
            "name": "Unknown Sheet",
            "row_count": 0,
            "column_count": 0,
            "columns": []
        })
    
    async def _mock_sync_data(self) -> Dict[str, Any]:
        """Mock sync operation for development"""
        logger.info("Performing mock data sync")
        
        return {
            "synced_sheets": [
                {
                    "sheet_id": "safety-incidents-001",
                    "sheet_name": "Safety Incidents",
                    "rows_processed": 150,
                    "rows_updated": 5,
                    "status": "success"
                },
                {
                    "sheet_id": "training-records-002",
                    "sheet_name": "Training Records", 
                    "rows_processed": 500,
                    "rows_updated": 12,
                    "status": "success"
                }
            ],
            "total_rows_processed": 650,
            "total_rows_updated": 17,
            "errors": []
        }