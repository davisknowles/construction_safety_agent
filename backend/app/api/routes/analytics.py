from fastapi import APIRouter, HTTPException, Depends, Request
from pydantic import BaseModel
from typing import Dict, List, Optional, Any
import asyncio
from datetime import datetime
from sqlalchemy.orm import Session

from app.core.logging import logger
from app.core.database import get_db
from app.services.analytics_engine import AnalyticsEngine

router = APIRouter()

class AnalyticsRequest(BaseModel):
    """Analytics request model"""
    query: str
    parameters: Optional[Dict[str, Any]] = None
    filters: Optional[Dict[str, Any]] = None
    time_range: Optional[Dict[str, str]] = None

class MetricsRequest(BaseModel):
    """Metrics calculation request"""
    metric_type: str
    dimensions: List[str]
    filters: Optional[Dict[str, Any]] = None
    aggregation: str = "sum"

@router.post("/query")
async def execute_analytics_query(request: AnalyticsRequest, db: Session = Depends(get_db)):
    """Execute analytical query directly"""
    try:
        logger.info(f"Executing analytics query: {request.query}")
        
        analytics_engine = AnalyticsEngine(db_session=db)
        
        # Extract entities from parameters or analyze query
        entities = request.parameters or {}
        
        # Add any filter context from request
        context = {
            "filters": request.filters,
            "time_range": request.time_range
        }
        
        # Add department filter if specified
        if request.filters and "department" in request.filters:
            context["department"] = request.filters["department"]
        
        # Add date range if specified
        if request.time_range:
            if "start_date" in request.time_range:
                context["start_date"] = request.time_range["start_date"]
            if "end_date" in request.time_range:
                context["end_date"] = request.time_range["end_date"]
        
        result = await analytics_engine.process_query(
            query=request.query,
            entities=entities,
            context=context
        )
        
        return result
        
    except Exception as e:
        logger.error(f"Analytics query failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/metrics")
async def calculate_metrics(request: MetricsRequest, db: Session = Depends(get_db)):
    """Calculate specific safety metrics"""
    try:
        logger.info(f"Calculating {request.metric_type} metrics")
        
        analytics_engine = AnalyticsEngine(db_session=db)
        
        # Convert metrics request to analytical query
        query = f"Calculate {request.aggregation} of {request.metric_type}"
        if request.dimensions:
            query += f" by {', '.join(request.dimensions)}"
        
        entities = {
            "metrics": [request.metric_type],
            "dimensions": request.dimensions
        }
        
        context = {"filters": request.filters}
        if request.filters and "department" in request.filters:
            context["department"] = request.filters["department"]
        
        result = await analytics_engine.process_query(
            query=query,
            entities=entities,
            context=context
        )
        
        return result
        
    except Exception as e:
        logger.error(f"Metrics calculation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/dashboard/summary")
async def get_dashboard_summary(db: Session = Depends(get_db)):
    """Get summary statistics for dashboard"""
    try:
        analytics_engine = AnalyticsEngine(db_session=db)
        
        # Use database service to get quick summary metrics
        from app.services.database_service import IncidentService, TrainingService, AuditService
        
        # Get direct metrics from database services - faster than full analytics queries
        incident_metrics = IncidentService.get_incident_metrics(db)
        training_metrics = TrainingService.get_training_metrics(db)
        audit_metrics = AuditService.get_audit_metrics(db)
        
        # Execute a few key analytical queries for trends
        summary_data = {
            "total_incidents": incident_metrics.get("total_incidents", 0),
            "open_incidents": incident_metrics.get("open_incidents", 0),
            "high_priority_incidents": incident_metrics.get("high_priority_incidents", 0),
            "avg_resolution_time": incident_metrics.get("average_resolution_time", 0),
            "training_completion_rate": training_metrics.get("training_completion_rate", 0),
            "compliance_score": audit_metrics.get("compliance_score", 0),
            "severity_distribution": incident_metrics.get("incidents_by_severity", {}),
            "department_breakdown": incident_metrics.get("incidents_by_department", {})
        }
        
        # Add time series data if possible
        try:
            trends_result = await analytics_engine.process_query(
                query="Show monthly incident trends",
                entities={"metrics": ["incidents"]},
                context={}
            )
            
            if "results" in trends_result and "detailed_results" in trends_result["results"]:
                detailed = trends_result["results"]["detailed_results"]
                summary_data["monthly_trends"] = _extract_trends(detailed)
                
        except Exception as trend_error:
            logger.warning(f"Trend calculation failed: {trend_error}")
            summary_data["monthly_trends"] = {}
        
        return {
            "summary": summary_data,
            "last_updated": datetime.now().isoformat(),
            "data_sources": ["database_incidents", "training_records", "safety_audits"]
        }
        
    except Exception as e:
        logger.error(f"Dashboard summary failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

def _extract_total_count(data: Dict) -> int:
    """Extract total count from analytics result"""
    if "overall" in data and "incidents" in data["overall"]:
        return data["overall"]["incidents"].get("total_count", 0)
    return 0

def _extract_average_time(data: Dict) -> float:
    """Extract average time from analytics result"""
    if "overall" in data and "resolution_time" in data["overall"]:
        return data["overall"]["resolution_time"].get("average_hours", 0.0)
    return 0.0

def _extract_distribution(data: Dict) -> Dict:
    """Extract distribution data from analytics result"""
    if "overall" in data and "incidents" in data["overall"]:
        return data["overall"]["incidents"].get("by_severity", {})
    return {}

def _extract_trends(data: Dict) -> Dict:
    """Extract trend data from analytics result"""
    if "time_series" in data:
        return data["time_series"].get("incident_counts", {})
    return {}

@router.get("/available-metrics")
async def get_available_metrics():
    """Get list of available metrics for analysis"""
    return {
        "safety_metrics": [
            {
                "name": "incidents",
                "description": "Safety incidents and accidents",
                "aggregations": ["count", "sum", "average"],
                "dimensions": ["department", "severity", "type", "status"]
            },
            {
                "name": "resolution_time",
                "description": "Time to resolve incidents",
                "aggregations": ["average", "median", "min", "max"],
                "dimensions": ["department", "severity", "assignee"]
            },
            {
                "name": "training_hours",
                "description": "Safety training completion",
                "aggregations": ["sum", "average", "count"],
                "dimensions": ["department", "employee", "course_type"]
            },
            {
                "name": "compliance_rate",
                "description": "Safety compliance percentage",
                "aggregations": ["average", "min", "max"],
                "dimensions": ["department", "audit_type", "period"]
            }
        ],
        "time_dimensions": ["daily", "weekly", "monthly", "quarterly", "yearly"],
        "filters": ["department", "date_range", "severity", "status", "type"]
    }

@router.get("/health")
async def analytics_health(db: Session = Depends(get_db)):
    """Check analytics service health"""
    try:
        analytics_engine = AnalyticsEngine(db_session=db)
        
        # Test basic functionality and database connectivity
        test_result = await analytics_engine.process_query(
            query="Count incidents",
            entities={},
            context={}
        )
        
        # Test database connectivity
        from app.services.database_service import IncidentService
        incident_count = IncidentService.get_incident_metrics(db).get("total_incidents", 0)
        
        return {
            "status": "healthy",
            "test_query_success": "error" not in test_result,
            "database_connectivity": True,
            "total_incidents_in_db": incident_count,
            "supported_operations": analytics_engine.supported_operations
        }
        
    except Exception as e:
        logger.error(f"Analytics health check failed: {e}")
        return {
            "status": "unhealthy",
            "error": str(e),
            "database_connectivity": False
        }