from fastapi import APIRouter, HTTPException, Depends, Request
from pydantic import BaseModel
from typing import Dict, List, Optional, Any
import asyncio

from app.core.logging import logger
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
async def execute_analytics_query(request: AnalyticsRequest):
    """Execute analytical query directly"""
    try:
        logger.info(f"Executing analytics query: {request.query}")
        
        analytics_engine = AnalyticsEngine()
        
        # Extract entities from parameters or analyze query
        entities = request.parameters or {}
        
        result = await analytics_engine.process_query(
            query=request.query,
            entities=entities,
            context={
                "filters": request.filters,
                "time_range": request.time_range
            }
        )
        
        return result
        
    except Exception as e:
        logger.error(f"Analytics query failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/metrics")
async def calculate_metrics(request: MetricsRequest):
    """Calculate specific safety metrics"""
    try:
        logger.info(f"Calculating {request.metric_type} metrics")
        
        analytics_engine = AnalyticsEngine()
        
        # Convert metrics request to analytical query
        query = f"Calculate {request.aggregation} of {request.metric_type}"
        if request.dimensions:
            query += f" by {', '.join(request.dimensions)}"
        
        entities = {
            "metrics": [request.metric_type],
            "dimensions": request.dimensions
        }
        
        result = await analytics_engine.process_query(
            query=query,
            entities=entities,
            context={"filters": request.filters}
        )
        
        return result
        
    except Exception as e:
        logger.error(f"Metrics calculation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/dashboard/summary")
async def get_dashboard_summary():
    """Get summary statistics for dashboard"""
    try:
        analytics_engine = AnalyticsEngine()
        
        # Execute multiple summary queries
        queries = [
            "Count total incidents this month",
            "Calculate average resolution time",
            "Show incident distribution by severity",
            "Calculate monthly incident trends"
        ]
        
        summary_data = {}
        
        for query in queries:
            try:
                result = await analytics_engine.process_query(
                    query=query,
                    entities={},
                    context={}
                )
                
                # Extract key metrics from result
                if "results" in result and "detailed_results" in result["results"]:
                    detailed = result["results"]["detailed_results"]
                    
                    if "total incidents" in query.lower():
                        summary_data["total_incidents"] = _extract_total_count(detailed)
                    elif "resolution time" in query.lower():
                        summary_data["avg_resolution_time"] = _extract_average_time(detailed)
                    elif "severity" in query.lower():
                        summary_data["severity_distribution"] = _extract_distribution(detailed)
                    elif "trends" in query.lower():
                        summary_data["monthly_trends"] = _extract_trends(detailed)
                        
            except Exception as query_error:
                logger.warning(f"Summary query failed: {query} - {query_error}")
                continue
        
        return {
            "summary": summary_data,
            "last_updated": "2024-01-01T00:00:00Z",  # Replace with actual timestamp
            "data_sources": ["smartsheet_incidents", "safety_reports"]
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
async def analytics_health():
    """Check analytics service health"""
    try:
        analytics_engine = AnalyticsEngine()
        
        # Test basic functionality
        test_result = await analytics_engine.process_query(
            query="Count incidents",
            entities={},
            context={}
        )
        
        return {
            "status": "healthy",
            "test_query_success": "error" not in test_result,
            "supported_operations": analytics_engine.supported_operations
        }
        
    except Exception as e:
        logger.error(f"Analytics health check failed: {e}")
        return {
            "status": "unhealthy",
            "error": str(e)
        }