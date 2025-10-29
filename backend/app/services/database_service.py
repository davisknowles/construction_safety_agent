"""
Database service layer for CRUD operations
"""
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func, desc
from datetime import datetime, timedelta

from app.models.database import (
    SafetyIncident, Employee, TrainingRecord, TrainingCourse,
    SafetyAudit, DocumentStore, DocumentChunk, QueryHistory,
    SyncLog, User, IncidentTrainingRelation, SystemMetrics,
    SeverityEnum, StatusEnum, QueryTypeEnum
)
from app.core.logging import logger

class IncidentService:
    """Service for safety incident operations"""
    
    @staticmethod
    def create_incident(db: Session, incident_data: Dict[str, Any]) -> SafetyIncident:
        """Create a new safety incident"""
        incident = SafetyIncident(**incident_data)
        db.add(incident)
        db.commit()
        db.refresh(incident)
        logger.info(f"Created incident: {incident.incident_id}")
        return incident
    
    @staticmethod
    def get_incident(db: Session, incident_id: str) -> Optional[SafetyIncident]:
        """Get incident by ID"""
        return db.query(SafetyIncident).filter(
            SafetyIncident.incident_id == incident_id
        ).first()
    
    @staticmethod
    def get_incidents(
        db: Session,
        department: Optional[str] = None,
        severity: Optional[SeverityEnum] = None,
        status: Optional[StatusEnum] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[SafetyIncident]:
        """Get incidents with filters"""
        query = db.query(SafetyIncident)
        
        if department:
            query = query.filter(SafetyIncident.department == department)
        if severity:
            query = query.filter(SafetyIncident.severity == severity)
        if status:
            query = query.filter(SafetyIncident.status == status)
        if start_date:
            query = query.filter(SafetyIncident.reported_date >= start_date)
        if end_date:
            query = query.filter(SafetyIncident.reported_date <= end_date)
        
        return query.order_by(desc(SafetyIncident.reported_date)).offset(offset).limit(limit).all()
    
    @staticmethod
    def update_incident(db: Session, incident_id: str, update_data: Dict[str, Any]) -> Optional[SafetyIncident]:
        """Update an incident"""
        incident = IncidentService.get_incident(db, incident_id)
        if incident:
            for key, value in update_data.items():
                if hasattr(incident, key):
                    setattr(incident, key, value)
            incident.updated_at = datetime.utcnow()
            db.commit()
            db.refresh(incident)
        return incident
    
    @staticmethod
    def get_incident_metrics(db: Session, department: Optional[str] = None) -> Dict[str, Any]:
        """Get incident analytics metrics"""
        query = db.query(SafetyIncident)
        if department:
            query = query.filter(SafetyIncident.department == department)
        
        # Basic counts
        total_count = query.count()
        open_count = query.filter(SafetyIncident.status == StatusEnum.OPEN).count()
        high_priority = query.filter(SafetyIncident.severity.in_([SeverityEnum.HIGH, SeverityEnum.CRITICAL])).count()
        
        # Average resolution time for resolved incidents
        resolved_incidents = query.filter(
            SafetyIncident.status == StatusEnum.RESOLVED,
            SafetyIncident.resolution_time_hours.isnot(None)
        )
        avg_resolution = db.query(func.avg(SafetyIncident.resolution_time_hours)).filter(
            SafetyIncident.status == StatusEnum.RESOLVED
        ).scalar() or 0
        
        # Incidents by department
        dept_counts = db.query(
            SafetyIncident.department,
            func.count(SafetyIncident.id).label('count')
        ).group_by(SafetyIncident.department).all()
        
        # Incidents by severity
        severity_counts = db.query(
            SafetyIncident.severity,
            func.count(SafetyIncident.id).label('count')
        ).group_by(SafetyIncident.severity).all()
        
        return {
            "total_incidents": total_count,
            "open_incidents": open_count,
            "high_priority_incidents": high_priority,
            "average_resolution_time": round(avg_resolution, 2),
            "incidents_by_department": {dept: count for dept, count in dept_counts},
            "incidents_by_severity": {severity.value: count for severity, count in severity_counts}
        }

class TrainingService:
    """Service for training operations"""
    
    @staticmethod
    def create_employee(db: Session, employee_data: Dict[str, Any]) -> Employee:
        """Create a new employee"""
        employee = Employee(**employee_data)
        db.add(employee)
        db.commit()
        db.refresh(employee)
        return employee
    
    @staticmethod
    def get_employee(db: Session, employee_id: str) -> Optional[Employee]:
        """Get employee by ID"""
        return db.query(Employee).filter(Employee.employee_id == employee_id).first()
    
    @staticmethod
    def record_training_completion(db: Session, training_data: Dict[str, Any]) -> TrainingRecord:
        """Record a training completion"""
        training_record = TrainingRecord(**training_data)
        db.add(training_record)
        db.commit()
        db.refresh(training_record)
        return training_record
    
    @staticmethod
    def get_employee_training_status(db: Session, employee_id: str) -> Dict[str, Any]:
        """Get comprehensive training status for an employee"""
        employee = TrainingService.get_employee(db, employee_id)
        if not employee:
            return {}
        
        # Get all training records
        training_records = db.query(TrainingRecord).filter(
            TrainingRecord.employee_id == employee.id
        ).join(TrainingCourse).all()
        
        # Get mandatory courses for department
        mandatory_courses = db.query(TrainingCourse).filter(
            or_(
                TrainingCourse.is_mandatory == True,
                TrainingCourse.department_specific == employee.department
            )
        ).all()
        
        # Calculate completion status
        completed_courses = {record.course_id for record in training_records}
        required_courses = {course.id for course in mandatory_courses}
        
        # Check for expired certifications
        expired_certifications = []
        expiring_soon = []
        current_date = datetime.utcnow()
        
        for record in training_records:
            if record.expiry_date:
                if record.expiry_date < current_date:
                    expired_certifications.append(record)
                elif record.expiry_date < current_date + timedelta(days=30):
                    expiring_soon.append(record)
        
        completion_rate = len(completed_courses & required_courses) / len(required_courses) * 100 if required_courses else 100
        
        return {
            "employee": employee,
            "completion_rate": round(completion_rate, 1),
            "total_training_hours": sum(record.course.duration_hours for record in training_records),
            "completed_courses": len(completed_courses),
            "required_courses": len(required_courses),
            "expired_certifications": len(expired_certifications),
            "expiring_soon": len(expiring_soon),
            "training_records": training_records
        }
    
    @staticmethod
    def get_training_metrics(db: Session, department: Optional[str] = None) -> Dict[str, Any]:
        """Get training analytics metrics"""
        query = db.query(Employee)
        if department:
            query = query.filter(Employee.department == department)
        
        employees = query.all()
        total_employees = len(employees)
        
        if total_employees == 0:
            return {"training_completion_rate": 0, "upcoming_trainings": 0}
        
        # Calculate overall completion rate
        completion_rates = []
        upcoming_expirations = 0
        
        for employee in employees:
            status = TrainingService.get_employee_training_status(db, employee.employee_id)
            completion_rates.append(status.get("completion_rate", 0))
            upcoming_expirations += status.get("expiring_soon", 0)
        
        avg_completion_rate = sum(completion_rates) / len(completion_rates) if completion_rates else 0
        
        return {
            "training_completion_rate": round(avg_completion_rate, 1),
            "upcoming_trainings": upcoming_expirations,
            "total_employees": total_employees
        }

class AuditService:
    """Service for safety audit operations"""
    
    @staticmethod
    def create_audit(db: Session, audit_data: Dict[str, Any]) -> SafetyAudit:
        """Create a new safety audit"""
        audit = SafetyAudit(**audit_data)
        db.add(audit)
        db.commit()
        db.refresh(audit)
        return audit
    
    @staticmethod
    def get_audit_metrics(db: Session, department: Optional[str] = None) -> Dict[str, Any]:
        """Get audit analytics metrics"""
        query = db.query(SafetyAudit)
        if department:
            query = query.filter(SafetyAudit.department == department)
        
        # Average compliance score
        avg_compliance = db.query(func.avg(SafetyAudit.compliance_score)).filter(
            SafetyAudit.department == department if department else True
        ).scalar() or 0
        
        # Recent audits (last 30 days)
        recent_date = datetime.utcnow() - timedelta(days=30)
        recent_audits = query.filter(SafetyAudit.audit_date >= recent_date).count()
        
        return {
            "compliance_score": round(avg_compliance, 1),
            "recent_audits": recent_audits
        }

class DocumentService:
    """Service for document operations"""
    
    @staticmethod
    def create_document(db: Session, document_data: Dict[str, Any]) -> DocumentStore:
        """Create a new document"""
        document = DocumentStore(**document_data)
        db.add(document)
        db.commit()
        db.refresh(document)
        return document
    
    @staticmethod
    def create_document_chunk(db: Session, chunk_data: Dict[str, Any]) -> DocumentChunk:
        """Create a document chunk"""
        chunk = DocumentChunk(**chunk_data)
        db.add(chunk)
        db.commit()
        db.refresh(chunk)
        return chunk
    
    @staticmethod
    def get_documents(
        db: Session,
        document_type: Optional[str] = None,
        department: Optional[str] = None,
        is_active: bool = True
    ) -> List[DocumentStore]:
        """Get documents with filters"""
        query = db.query(DocumentStore).filter(DocumentStore.is_active == is_active)
        
        if document_type:
            query = query.filter(DocumentStore.document_type == document_type)
        if department:
            query = query.filter(DocumentStore.department == department)
        
        return query.order_by(desc(DocumentStore.updated_at)).all()

class QueryService:
    """Service for query history and analytics"""
    
    @staticmethod
    def log_query(db: Session, query_data: Dict[str, Any]) -> QueryHistory:
        """Log a query for analytics"""
        query_history = QueryHistory(**query_data)
        db.add(query_history)
        db.commit()
        db.refresh(query_history)
        return query_history
    
    @staticmethod
    def get_query_analytics(db: Session, days: int = 30) -> Dict[str, Any]:
        """Get query usage analytics"""
        start_date = datetime.utcnow() - timedelta(days=days)
        
        # Query counts by type
        query_types = db.query(
            QueryHistory.query_type,
            func.count(QueryHistory.id).label('count')
        ).filter(QueryHistory.created_at >= start_date).group_by(QueryHistory.query_type).all()
        
        # Average processing times
        avg_processing_time = db.query(
            func.avg(QueryHistory.processing_time)
        ).filter(QueryHistory.created_at >= start_date).scalar() or 0
        
        # User satisfaction (average rating)
        avg_rating = db.query(
            func.avg(QueryHistory.user_rating)
        ).filter(
            QueryHistory.created_at >= start_date,
            QueryHistory.user_rating.isnot(None)
        ).scalar() or 0
        
        return {
            "query_types": {qt.value: count for qt, count in query_types},
            "average_processing_time": round(avg_processing_time, 3),
            "average_rating": round(avg_rating, 2),
            "total_queries": sum(count for _, count in query_types)
        }

class SyncService:
    """Service for data synchronization operations"""
    
    @staticmethod
    def log_sync(db: Session, sync_data: Dict[str, Any]) -> SyncLog:
        """Log a synchronization operation"""
        sync_log = SyncLog(**sync_data)
        db.add(sync_log)
        db.commit()
        db.refresh(sync_log)
        return sync_log
    
    @staticmethod
    def get_latest_sync_status(db: Session) -> Dict[str, Any]:
        """Get the latest sync status for all sources"""
        latest_syncs = db.query(SyncLog).order_by(desc(SyncLog.started_at)).limit(10).all()
        
        sync_status = {}
        for sync in latest_syncs:
            if sync.source not in sync_status:
                sync_status[sync.source] = {
                    "last_sync": sync.started_at,
                    "status": sync.status,
                    "records_processed": sync.records_processed
                }
        
        return sync_status