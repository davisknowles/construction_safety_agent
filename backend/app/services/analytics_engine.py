import pandas as pd
import polars as pl
import numpy as np
from typing import Dict, List, Any, Optional, Union
import asyncio
from datetime import datetime, timedelta
import json
import re
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.logging import logger
from app.services.database_service import IncidentService, TrainingService, AuditService
from app.models.database import SafetyIncident, Employee, TrainingRecord, SafetyAudit

class AnalyticsEngine:
    """Advanced analytics engine for structured data queries"""
    
    def __init__(self, db_session: Session):
        self.db = db_session
        self.data_cache = {}
        self.query_cache = {}
        self.supported_operations = {
            'aggregations': ['sum', 'mean', 'count', 'min', 'max', 'median', 'std'],
            'temporal': ['daily', 'weekly', 'monthly', 'quarterly', 'yearly'],
            'filters': ['equals', 'contains', 'greater_than', 'less_than', 'in_range'],
            'grouping': ['department', 'status', 'type', 'priority', 'assignee']
        }
    
    async def process_query(
        self, 
        query: str, 
        entities: Dict[str, List[str]], 
        context: Dict = None
    ) -> Dict[str, Any]:
        """Process analytical query and return structured results"""
        try:
            logger.info(f"Processing analytical query: {query}")
            
            # Parse query to extract analytical operations
            query_plan = await self._parse_analytical_query(query, entities)
            
            # Execute query plan
            results = await self._execute_query_plan(query_plan, context)
            
            # Format results for presentation
            formatted_results = await self._format_results(results, query_plan)
            
            return {
                "query": query,
                "query_plan": query_plan,
                "results": formatted_results,
                "execution_time": formatted_results.get("execution_time", 0),
                "data_sources": formatted_results.get("data_sources", []),
                "visualization_hints": self._generate_visualization_hints(query_plan, results)
            }
            
        except Exception as e:
            logger.error(f"Analytics query processing failed: {e}")
            return {
                "query": query,
                "error": str(e),
                "results": None
            }
    
    async def _parse_analytical_query(self, query: str, entities: Dict) -> Dict:
        """Parse query to create execution plan"""
        query_lower = query.lower()
        
        plan = {
            "operation_type": "analysis",
            "aggregations": [],
            "filters": [],
            "grouping": [],
            "time_range": None,
            "metrics": [],
            "sorting": None
        }
        
        # Detect aggregation operations
        for agg in self.supported_operations['aggregations']:
            if agg in query_lower or f"{agg}(" in query_lower:
                plan["aggregations"].append(agg)
        
        # Detect time-based operations
        for temporal in self.supported_operations['temporal']:
            if temporal in query_lower:
                plan["time_grouping"] = temporal
        
        # Extract time periods from entities
        if entities.get('time_periods'):
            plan["time_range"] = entities['time_periods']
        
        # Extract departments for filtering/grouping
        if entities.get('departments'):
            plan["filters"].append({
                "field": "department",
                "operator": "in",
                "values": entities['departments']
            })
        
        # Detect grouping requirements
        grouping_keywords = ['by', 'per', 'group by', 'breakdown by']
        for keyword in grouping_keywords:
            if keyword in query_lower:
                # Extract what comes after the grouping keyword
                pattern = f"{keyword}\\s+(\\w+)"
                match = re.search(pattern, query_lower)
                if match:
                    group_field = match.group(1)
                    if group_field in self.supported_operations['grouping']:
                        plan["grouping"].append(group_field)
        
        # Detect metrics to calculate
        safety_metrics = {
            'incidents': ['incident', 'accident', 'injury'],
            'resolution_time': ['resolution', 'response', 'completion'],
            'training_hours': ['training', 'education', 'course'],
            'compliance_rate': ['compliance', 'adherence', 'violation']
        }
        
        for metric, keywords in safety_metrics.items():
            if any(keyword in query_lower for keyword in keywords):
                plan["metrics"].append(metric)
        
        # Default metric if none detected
        if not plan["metrics"]:
            plan["metrics"] = ["incidents"]
        
        logger.info(f"Generated query plan: {plan}")
        return plan
    
    async def _execute_query_plan(self, plan: Dict, context: Dict = None) -> Dict:
        """Execute the analytical query plan"""
        start_time = asyncio.get_event_loop().time()
        
        try:
            # Load data based on metrics requested
            data_sources = []
            combined_data = pd.DataFrame()
            
            if "incidents" in plan["metrics"]:
                incident_data = await self._load_safety_data(context)
                if not incident_data.empty:
                    combined_data = incident_data
                    data_sources.append("safety_incidents")
            
            # Load training data if needed
            if "training_hours" in plan["metrics"] or "training" in str(plan).lower():
                training_data = await self._load_training_data(context)
                if not training_data.empty:
                    data_sources.append("training_records")
                    # Merge with incident data if available
                    if not combined_data.empty:
                        # For now, use incident data as primary and add training context
                        pass
                    else:
                        combined_data = training_data
            
            # Load audit data if compliance metrics requested
            if "compliance" in str(plan).lower() or "audit" in str(plan).lower():
                audit_data = await self._load_audit_data(context)
                if not audit_data.empty:
                    data_sources.append("safety_audits")
            
            # If no data loaded, return empty results
            if combined_data.empty:
                logger.warning("No data available for analysis")
                return {
                    "data": {"message": "No data available for the specified criteria"},
                    "execution_time": asyncio.get_event_loop().time() - start_time,
                    "row_count": 0,
                    "data_sources": []
                }
            
            # Apply filters
            filtered_data = self._apply_filters(combined_data, plan.get("filters", []))
            
            # Apply time range filtering
            if plan.get("time_range"):
                filtered_data = self._apply_time_filter(filtered_data, plan["time_range"])
            
            # Perform aggregations
            results = {}
            
            if plan.get("grouping"):
                # Group by specified fields
                for group_field in plan["grouping"]:
                    grouped_results = self._perform_grouped_analysis(
                        filtered_data, 
                        group_field, 
                        plan["metrics"], 
                        plan["aggregations"]
                    )
                    results[f"by_{group_field}"] = grouped_results
            else:
                # Overall aggregation
                overall_results = self._perform_overall_analysis(
                    filtered_data, 
                    plan["metrics"], 
                    plan["aggregations"]
                )
                results["overall"] = overall_results
            
            # Add time-based analysis if requested
            if plan.get("time_grouping"):
                time_series = self._perform_time_series_analysis(
                    filtered_data, 
                    plan["time_grouping"], 
                    plan["metrics"]
                )
                results["time_series"] = time_series
            
            # Add database-specific metrics if available
            results["database_metrics"] = await self._get_database_metrics(context)
            
            execution_time = asyncio.get_event_loop().time() - start_time
            
            return {
                "data": results,
                "execution_time": execution_time,
                "row_count": len(filtered_data),
                "data_sources": data_sources
            }
            
        except Exception as e:
            logger.error(f"Query execution failed: {e}")
            raise
    
    async def _load_safety_data(self, context: Dict = None) -> pd.DataFrame:
        """Load safety data from database"""
        try:
            # Extract filter parameters from context
            department = context.get('department') if context else None
            start_date = context.get('start_date') if context else None
            end_date = context.get('end_date') if context else None
            
            # Get incidents from database
            incidents = IncidentService.get_incidents(
                db=self.db,
                department=department,
                start_date=start_date,
                end_date=end_date,
                limit=10000  # Large limit for analytics
            )
            
            if not incidents:
                logger.warning("No incidents found in database, returning empty DataFrame")
                return pd.DataFrame()
            
            # Convert SQLAlchemy objects to DataFrame
            data = []
            for incident in incidents:
                # Get related employee data if available
                employee_name = None
                if incident.reported_by_id:
                    employee = self.db.query(Employee).filter(Employee.id == incident.reported_by_id).first()
                    employee_name = f"{employee.first_name} {employee.last_name}" if employee else None
                
                incident_data = {
                    'incident_id': incident.incident_id,
                    'department': incident.department,
                    'incident_type': incident.incident_type,
                    'status': incident.status.value if incident.status else 'Unknown',
                    'severity': incident.severity.value if incident.severity else 'Unknown',
                    'reported_date': incident.reported_date,
                    'resolution_time_hours': incident.resolution_time_hours or 0,
                    'cost_impact': incident.cost_impact or 0,
                    'employees_affected': incident.employees_affected or 1,
                    'reported_by': employee_name,
                    'description': incident.description or '',
                    'location': incident.location or '',
                    'created_at': incident.created_at,
                    'updated_at': incident.updated_at
                }
                data.append(incident_data)
            
            df = pd.DataFrame(data)
            
            # Add derived columns for analytics
            if not df.empty:
                # Calculate training hours from related training records
                df['training_hours'] = df.apply(
                    lambda row: self._get_employee_training_hours(row['reported_by']), 
                    axis=1
                )
                
                # Ensure reported_date is datetime
                if 'reported_date' in df.columns:
                    df['reported_date'] = pd.to_datetime(df['reported_date'])
            
            logger.info(f"Loaded {len(df)} safety records from database")
            return df
            
        except Exception as e:
            logger.error(f"Failed to load safety data from database: {e}")
            # Return empty DataFrame on error
            return pd.DataFrame()
    
    def _apply_filters(self, data: pd.DataFrame, filters: List[Dict]) -> pd.DataFrame:
        """Apply filters to data"""
        filtered_data = data.copy()
        
        for filter_config in filters:
            field = filter_config.get("field")
            operator = filter_config.get("operator")
            values = filter_config.get("values", [])
            
            if field not in filtered_data.columns:
                continue
            
            if operator == "in":
                filtered_data = filtered_data[filtered_data[field].isin(values)]
            elif operator == "equals":
                filtered_data = filtered_data[filtered_data[field] == values[0]]
            elif operator == "greater_than":
                filtered_data = filtered_data[filtered_data[field] > values[0]]
            elif operator == "less_than":
                filtered_data = filtered_data[filtered_data[field] < values[0]]
        
        logger.info(f"Applied filters, {len(filtered_data)} records remaining")
        return filtered_data
    
    def _apply_time_filter(self, data: pd.DataFrame, time_periods: List[str]) -> pd.DataFrame:
        """Apply time-based filtering"""
        # Simple implementation - in production would be more sophisticated
        current_date = datetime.now()
        
        for period in time_periods:
            if 'q3' in period.lower():
                # Filter for Q3 (July-September)
                data = data[data['reported_date'].dt.quarter == 3]
            elif 'last month' in period.lower():
                last_month = current_date - timedelta(days=30)
                data = data[data['reported_date'] >= last_month]
        
        return data
    
    def _perform_grouped_analysis(
        self, 
        data: pd.DataFrame, 
        group_field: str, 
        metrics: List[str], 
        aggregations: List[str]
    ) -> Dict:
        """Perform grouped analysis"""
        results = {}
        
        if group_field not in data.columns:
            return results
        
        grouped = data.groupby(group_field)
        
        for metric in metrics:
            metric_results = {}
            
            if metric == "incidents":
                metric_results['count'] = grouped.size().to_dict()
                if 'mean' in aggregations:
                    metric_results['avg_severity'] = grouped['severity'].apply(
                        lambda x: (x == 'Critical').sum() / len(x) * 100
                    ).to_dict()
            
            elif metric == "resolution_time":
                if 'mean' in aggregations:
                    metric_results['avg_hours'] = grouped['resolution_time_hours'].mean().to_dict()
                if 'max' in aggregations:
                    metric_results['max_hours'] = grouped['resolution_time_hours'].max().to_dict()
            
            elif metric == "training_hours":
                if 'sum' in aggregations:
                    metric_results['total_hours'] = grouped['training_hours'].sum().to_dict()
                if 'mean' in aggregations:
                    metric_results['avg_hours'] = grouped['training_hours'].mean().to_dict()
            
            results[metric] = metric_results
        
        return results
    
    def _perform_overall_analysis(
        self, 
        data: pd.DataFrame, 
        metrics: List[str], 
        aggregations: List[str]
    ) -> Dict:
        """Perform overall analysis without grouping"""
        results = {}
        
        for metric in metrics:
            metric_results = {}
            
            if metric == "incidents":
                metric_results['total_count'] = len(data)
                metric_results['by_severity'] = data['severity'].value_counts().to_dict()
                metric_results['by_status'] = data['status'].value_counts().to_dict()
            
            elif metric == "resolution_time":
                metric_results['average_hours'] = data['resolution_time_hours'].mean()
                metric_results['median_hours'] = data['resolution_time_hours'].median()
                metric_results['max_hours'] = data['resolution_time_hours'].max()
            
            results[metric] = metric_results
        
        return results
    
    def _perform_time_series_analysis(
        self, 
        data: pd.DataFrame, 
        time_grouping: str, 
        metrics: List[str]
    ) -> Dict:
        """Perform time series analysis"""
        results = {}
        
        # Group by time period
        if time_grouping == "monthly":
            data['time_group'] = data['reported_date'].dt.to_period('M')
        elif time_grouping == "weekly":
            data['time_group'] = data['reported_date'].dt.to_period('W')
        elif time_grouping == "daily":
            data['time_group'] = data['reported_date'].dt.to_period('D')
        else:
            data['time_group'] = data['reported_date'].dt.to_period('M')
        
        time_grouped = data.groupby('time_group')
        
        for metric in metrics:
            if metric == "incidents":
                results['incident_counts'] = time_grouped.size().to_dict()
                results['incident_counts'] = {str(k): v for k, v in results['incident_counts'].items()}
        
        return results
    
    async def _format_results(self, results: Dict, query_plan: Dict) -> Dict:
        """Format results for presentation"""
        formatted = {
            "summary": self._generate_summary(results, query_plan),
            "detailed_results": results.get("data", {}),
            "execution_time": results.get("execution_time", 0),
            "data_sources": results.get("data_sources", []),
            "insights": self._generate_insights(results.get("data", {}))
        }
        
        return formatted
    
    def _generate_summary(self, results: Dict, query_plan: Dict) -> str:
        """Generate natural language summary of results"""
        data = results.get("data", {})
        
        if "overall" in data:
            overall = data["overall"]
            if "incidents" in overall:
                total = overall["incidents"].get("total_count", 0)
                return f"Found {total} total incidents in the analyzed period."
        
        return "Analysis completed successfully."
    
    def _generate_insights(self, data: Dict) -> List[str]:
        """Generate analytical insights"""
        insights = []
        
        # Add basic insights based on data patterns
        if "overall" in data and "incidents" in data["overall"]:
            incidents = data["overall"]["incidents"]
            if "by_severity" in incidents:
                severity_counts = incidents["by_severity"]
                high_critical = severity_counts.get("High", 0) + severity_counts.get("Critical", 0)
                total = sum(severity_counts.values())
                if total > 0:
                    pct = (high_critical / total) * 100
                    insights.append(f"{pct:.1f}% of incidents are high or critical severity")
        
        return insights
    
    def _generate_visualization_hints(self, query_plan: Dict, results: Dict) -> Dict:
        """Generate hints for data visualization"""
        hints = {
            "recommended_charts": [],
            "x_axis": None,
            "y_axis": None,
            "grouping": None
        }
        
        if query_plan.get("time_grouping"):
            hints["recommended_charts"].append("line_chart")
            hints["x_axis"] = "time"
        
        if query_plan.get("grouping"):
            hints["recommended_charts"].append("bar_chart")
            hints["grouping"] = query_plan["grouping"][0]
        
        if "aggregations" in query_plan and query_plan["aggregations"]:
            hints["y_axis"] = query_plan["aggregations"][0]
        
        return hints
    
    def _get_employee_training_hours(self, employee_name: Optional[str]) -> float:
        """Get total training hours for an employee by name"""
        if not employee_name:
            return 0.0
        
        try:
            # Split name to find employee
            name_parts = employee_name.split(' ')
            if len(name_parts) >= 2:
                first_name, last_name = name_parts[0], name_parts[-1]
                employee = self.db.query(Employee).filter(
                    Employee.first_name == first_name,
                    Employee.last_name == last_name
                ).first()
                
                if employee:
                    training_status = TrainingService.get_employee_training_status(self.db, employee.employee_id)
                    return training_status.get('total_training_hours', 0.0)
        except Exception as e:
            logger.warning(f"Could not fetch training hours for {employee_name}: {e}")
        
        return 0.0
    
    async def _load_training_data(self, context: Dict = None) -> pd.DataFrame:
        """Load training data from database"""
        try:
            # Get all employees and their training status
            employees = self.db.query(Employee).all()
            
            if not employees:
                return pd.DataFrame()
            
            data = []
            for employee in employees:
                training_status = TrainingService.get_employee_training_status(self.db, employee.employee_id)
                
                employee_data = {
                    'employee_id': employee.employee_id,
                    'employee_name': f"{employee.first_name} {employee.last_name}",
                    'department': employee.department,
                    'completion_rate': training_status.get('completion_rate', 0),
                    'total_training_hours': training_status.get('total_training_hours', 0),
                    'completed_courses': training_status.get('completed_courses', 0),
                    'required_courses': training_status.get('required_courses', 0),
                    'expired_certifications': training_status.get('expired_certifications', 0),
                    'expiring_soon': training_status.get('expiring_soon', 0),
                    'created_at': employee.created_at,
                    'updated_at': employee.updated_at
                }
                data.append(employee_data)
            
            df = pd.DataFrame(data)
            logger.info(f"Loaded training data for {len(df)} employees")
            return df
            
        except Exception as e:
            logger.error(f"Failed to load training data: {e}")
            return pd.DataFrame()
    
    async def _load_audit_data(self, context: Dict = None) -> pd.DataFrame:
        """Load audit data from database"""
        try:
            audits = self.db.query(SafetyAudit).order_by(SafetyAudit.audit_date.desc()).limit(1000).all()
            
            if not audits:
                return pd.DataFrame()
            
            data = []
            for audit in audits:
                audit_data = {
                    'audit_id': audit.audit_id,
                    'department': audit.department,
                    'audit_date': audit.audit_date,
                    'compliance_score': audit.compliance_score,
                    'findings_count': audit.findings_count or 0,
                    'violations_count': audit.violations_count or 0,
                    'auditor_name': audit.auditor_name or '',
                    'created_at': audit.created_at,
                    'updated_at': audit.updated_at
                }
                data.append(audit_data)
            
            df = pd.DataFrame(data)
            if not df.empty and 'audit_date' in df.columns:
                df['audit_date'] = pd.to_datetime(df['audit_date'])
            
            logger.info(f"Loaded {len(df)} audit records")
            return df
            
        except Exception as e:
            logger.error(f"Failed to load audit data: {e}")
            return pd.DataFrame()
    
    async def _get_database_metrics(self, context: Dict = None) -> Dict[str, Any]:
        """Get additional metrics directly from database services"""
        try:
            department = context.get('department') if context else None
            
            # Get incident metrics
            incident_metrics = IncidentService.get_incident_metrics(self.db, department)
            
            # Get training metrics
            training_metrics = TrainingService.get_training_metrics(self.db, department)
            
            # Get audit metrics
            audit_metrics = AuditService.get_audit_metrics(self.db, department)
            
            return {
                "incidents": incident_metrics,
                "training": training_metrics,
                "audits": audit_metrics,
                "data_freshness": {
                    "last_updated": datetime.utcnow().isoformat(),
                    "source": "database"
                }
            }
            
        except Exception as e:
            logger.error(f"Failed to get database metrics: {e}")
            return {}