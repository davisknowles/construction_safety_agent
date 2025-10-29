# Import database models
from app.models.database import (
    # SQLAlchemy models
    Base,
    User,
    SafetyIncident, 
    Employee,
    TrainingCourse,
    TrainingRecord,
    SafetyAudit,
    DocumentStore,
    DocumentChunk,
    QueryHistory,
    SyncLog,
    IncidentTrainingRelation,
    SystemMetrics,
    # Enums
    SeverityEnum,
    StatusEnum,
    QueryTypeEnum
)

from pydantic import BaseModel, Field
from typing import Dict, List, Optional, Any, Union
from datetime import datetime
from enum import Enum

class QueryType(str, Enum):
    """Query type enumeration (Pydantic)"""
    CONVERSATIONAL = "conversational"
    ANALYTICAL = "analytical"
    HYBRID = "hybrid"

class Severity(str, Enum):
    """Incident severity levels (Pydantic)"""
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    CRITICAL = "Critical"

class Status(str, Enum):
    """Incident status (Pydantic)"""
    OPEN = "Open"
    IN_PROGRESS = "In Progress"
    RESOLVED = "Resolved"
    CLOSED = "Closed"

class SafetyIncident(BaseModel):
    """Safety incident data model"""
    incident_id: str
    reported_date: datetime
    department: str
    incident_type: str
    severity: Severity
    status: Status
    description: str
    resolution_notes: Optional[str] = None
    assignee: Optional[str] = None
    resolution_time_hours: Optional[float] = None
    smartsheet_row_id: Optional[str] = None
    last_modified: Optional[datetime] = None

    class Config:
        use_enum_values = True

class TrainingRecord(BaseModel):
    """Training record data model"""
    employee_id: str
    employee_name: str
    course_name: str
    completion_date: datetime
    training_hours: float
    department: str
    certification_type: Optional[str] = None
    expiry_date: Optional[datetime] = None
    smartsheet_row_id: Optional[str] = None

class SafetyAudit(BaseModel):
    """Safety audit data model"""
    audit_id: str
    audit_date: datetime
    department: str
    auditor: str
    compliance_score: float
    findings: str
    action_items: str
    followup_date: Optional[datetime] = None
    smartsheet_row_id: Optional[str] = None

class DocumentChunk(BaseModel):
    """Document chunk for vector storage"""
    chunk_id: str
    content: str
    source: str
    title: str
    chunk_index: int
    document_type: str
    timestamp: Optional[datetime] = None
    department: Optional[str] = None
    tags: List[str] = []
    embedding: Optional[List[float]] = None

class QueryRequest(BaseModel):
    """API query request model"""
    query: str = Field(..., description="The user query")
    context: Optional[Dict[str, Any]] = Field(None, description="Additional context")
    user_id: Optional[str] = Field(None, description="User identifier")
    session_id: Optional[str] = Field(None, description="Session identifier")

class QueryResponse(BaseModel):
    """API query response model"""
    query: str
    query_type: QueryType
    engine_used: str
    result: Dict[str, Any]
    metadata: Dict[str, Any]
    processing_time: float
    confidence: float

class AnalyticsQuery(BaseModel):
    """Analytics query model"""
    metric: str
    dimensions: List[str] = []
    filters: Optional[Dict[str, Any]] = None
    time_range: Optional[Dict[str, str]] = None
    aggregation: str = "sum"

class WebSocketMessage(BaseModel):
    """WebSocket message model"""
    type: str
    data: Dict[str, Any]
    timestamp: datetime = Field(default_factory=datetime.now)
    client_id: Optional[str] = None

class SyncStatus(BaseModel):
    """Data synchronization status"""
    source: str
    last_sync: Optional[datetime] = None
    status: str  # success, error, in_progress
    records_processed: int = 0
    records_updated: int = 0
    errors: List[str] = []

class HealthCheck(BaseModel):
    """Health check response"""
    status: str  # healthy, degraded, unhealthy
    services: Dict[str, bool]
    timestamp: datetime = Field(default_factory=datetime.now)
    details: Optional[Dict[str, Any]] = None