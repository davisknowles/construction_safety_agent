"""
Database models using SQLAlchemy ORM
"""
from sqlalchemy import Column, Integer, String, DateTime, Float, Text, Boolean, ForeignKey, Enum as SQLEnum, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime
import enum

Base = declarative_base()

# Enums for database
class SeverityEnum(enum.Enum):
    LOW = "Low"
    MEDIUM = "Medium" 
    HIGH = "High"
    CRITICAL = "Critical"

class StatusEnum(enum.Enum):
    OPEN = "Open"
    IN_PROGRESS = "In Progress"
    RESOLVED = "Resolved"
    CLOSED = "Closed"

class QueryTypeEnum(enum.Enum):
    CONVERSATIONAL = "conversational"
    ANALYTICAL = "analytical"
    HYBRID = "hybrid"

class User(Base):
    """User model for authentication and tracking"""
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(255), unique=True, index=True)
    full_name = Column(String(255))
    department = Column(String(100))
    role = Column(String(50), default="user")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_login = Column(DateTime)
    
    # Relationships
    queries = relationship("QueryHistory", back_populates="user")
    incidents = relationship("SafetyIncident", foreign_keys="SafetyIncident.assignee_id", back_populates="assignee")

class SafetyIncident(Base):
    """Safety incident database model"""
    __tablename__ = "safety_incidents"
    
    id = Column(Integer, primary_key=True, index=True)
    incident_id = Column(String(50), unique=True, index=True, nullable=False)
    reported_date = Column(DateTime, nullable=False, index=True)
    department = Column(String(100), index=True, nullable=False)
    incident_type = Column(String(100), nullable=False)
    severity = Column(SQLEnum(SeverityEnum), nullable=False, index=True)
    status = Column(SQLEnum(StatusEnum), default=StatusEnum.OPEN, index=True)
    description = Column(Text, nullable=False)
    resolution_notes = Column(Text)
    assignee_id = Column(Integer, ForeignKey("users.id"), index=True)
    resolution_time_hours = Column(Float)
    employees_affected = Column(Integer, default=1)
    cost_impact = Column(Float)
    location = Column(String(255))
    
    # Smartsheet integration
    smartsheet_row_id = Column(String(50), unique=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    resolved_at = Column(DateTime)
    
    # Relationships
    assignee = relationship("User", foreign_keys=[assignee_id], back_populates="incidents")
    training_relations = relationship("IncidentTrainingRelation", back_populates="incident")

class Employee(Base):
    """Employee model for training tracking"""
    __tablename__ = "employees"
    
    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(String(50), unique=True, index=True, nullable=False)
    employee_name = Column(String(255), nullable=False)
    department = Column(String(100), index=True, nullable=False)
    job_title = Column(String(150))
    hire_date = Column(DateTime)
    is_active = Column(Boolean, default=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    training_records = relationship("TrainingRecord", back_populates="employee")

class TrainingCourse(Base):
    """Training course catalog"""
    __tablename__ = "training_courses"
    
    id = Column(Integer, primary_key=True, index=True)
    course_code = Column(String(50), unique=True, index=True)
    course_name = Column(String(255), nullable=False)
    description = Column(Text)
    duration_hours = Column(Float, nullable=False)
    certification_type = Column(String(100))
    validity_months = Column(Integer)  # How long certification is valid
    is_mandatory = Column(Boolean, default=False)
    department_specific = Column(String(100))  # If specific to department
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    training_records = relationship("TrainingRecord", back_populates="course")

class TrainingRecord(Base):
    """Training completion records"""
    __tablename__ = "training_records"
    
    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False, index=True)
    course_id = Column(Integer, ForeignKey("training_courses.id"), nullable=False, index=True)
    completion_date = Column(DateTime, nullable=False, index=True)
    score = Column(Float)  # Training score/grade
    instructor = Column(String(255))
    location = Column(String(255))
    
    # Certification tracking
    certification_issued = Column(Boolean, default=False)
    certification_number = Column(String(100))
    expiry_date = Column(DateTime, index=True)
    
    # Smartsheet integration
    smartsheet_row_id = Column(String(50), unique=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    employee = relationship("Employee", back_populates="training_records")
    course = relationship("TrainingCourse", back_populates="training_records")

class SafetyAudit(Base):
    """Safety audit records"""
    __tablename__ = "safety_audits"
    
    id = Column(Integer, primary_key=True, index=True)
    audit_id = Column(String(50), unique=True, index=True, nullable=False)
    audit_date = Column(DateTime, nullable=False, index=True)
    department = Column(String(100), index=True, nullable=False)
    auditor = Column(String(255), nullable=False)
    audit_type = Column(String(100))  # Internal, External, Regulatory
    
    # Scoring
    compliance_score = Column(Float, nullable=False)  # 0-100
    max_possible_score = Column(Float, default=100)
    
    # Content
    scope = Column(Text)  # What was audited
    findings = Column(Text, nullable=False)
    action_items = Column(Text, nullable=False)
    recommendations = Column(Text)
    
    # Follow-up
    followup_date = Column(DateTime, index=True)
    followup_completed = Column(Boolean, default=False)
    followup_notes = Column(Text)
    
    # Smartsheet integration
    smartsheet_row_id = Column(String(50), unique=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class DocumentStore(Base):
    """Document storage for RAG system"""
    __tablename__ = "document_store"
    
    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(String(100), unique=True, index=True, nullable=False)
    title = Column(String(500), nullable=False)
    content = Column(Text, nullable=False)
    document_type = Column(String(100), index=True)  # policy, procedure, manual, etc.
    source = Column(String(255))  # file path, URL, etc.
    department = Column(String(100), index=True)
    tags = Column(JSON)  # List of tags
    
    # Versioning
    version = Column(String(20), default="1.0")
    is_active = Column(Boolean, default=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    chunks = relationship("DocumentChunk", back_populates="document", cascade="all, delete-orphan")

class DocumentChunk(Base):
    """Document chunks for vector search"""
    __tablename__ = "document_chunks"
    
    id = Column(Integer, primary_key=True, index=True)
    chunk_id = Column(String(100), unique=True, index=True, nullable=False)
    document_id = Column(Integer, ForeignKey("document_store.id"), nullable=False, index=True)
    content = Column(Text, nullable=False)
    chunk_index = Column(Integer, nullable=False)
    
    # Vector storage reference (ChromaDB ID)
    vector_id = Column(String(100), unique=True, index=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    document = relationship("DocumentStore", back_populates="chunks")

class QueryHistory(Base):
    """Query history and analytics"""
    __tablename__ = "query_history"
    
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(100), index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    
    # Query details
    query = Column(Text, nullable=False)
    query_type = Column(SQLEnum(QueryTypeEnum), nullable=False, index=True)
    engine_used = Column(String(50), nullable=False)
    
    # Results metadata
    confidence = Column(Float)
    processing_time = Column(Float)
    result_count = Column(Integer)
    
    # User feedback
    user_rating = Column(Integer)  # 1-5 stars
    user_feedback = Column(Text)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    # Relationships
    user = relationship("User", back_populates="queries")

class SyncLog(Base):
    """Data synchronization logging"""
    __tablename__ = "sync_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    source = Column(String(100), nullable=False, index=True)  # smartsheet, manual, etc.
    sync_type = Column(String(50), nullable=False)  # full, incremental, manual
    
    # Sync results
    status = Column(String(20), nullable=False, index=True)  # success, error, partial
    records_processed = Column(Integer, default=0)
    records_created = Column(Integer, default=0)
    records_updated = Column(Integer, default=0)
    records_failed = Column(Integer, default=0)
    
    # Error tracking
    error_message = Column(Text)
    error_details = Column(JSON)
    
    # Timing
    started_at = Column(DateTime, default=datetime.utcnow, index=True)
    completed_at = Column(DateTime)
    duration_seconds = Column(Float)

class IncidentTrainingRelation(Base):
    """Relationship between incidents and training (many-to-many)"""
    __tablename__ = "incident_training_relations"
    
    id = Column(Integer, primary_key=True, index=True)
    incident_id = Column(Integer, ForeignKey("safety_incidents.id"), nullable=False)
    training_course_id = Column(Integer, ForeignKey("training_courses.id"), nullable=False)
    
    # Relationship type
    relation_type = Column(String(50))  # required, recommended, completed
    notes = Column(Text)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    incident = relationship("SafetyIncident", back_populates="training_relations")
    training_course = relationship("TrainingCourse")

class SystemMetrics(Base):
    """System performance and usage metrics"""
    __tablename__ = "system_metrics"
    
    id = Column(Integer, primary_key=True, index=True)
    metric_name = Column(String(100), nullable=False, index=True)
    metric_value = Column(Float, nullable=False)
    metric_unit = Column(String(20))  # seconds, count, percentage, etc.
    
    # Context
    source = Column(String(100))  # service name
    tags = Column(JSON)  # Additional context
    
    # Timestamp
    recorded_at = Column(DateTime, default=datetime.utcnow, index=True)