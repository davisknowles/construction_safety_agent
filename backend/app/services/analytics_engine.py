import pandas as pd
import polars as pl
import numpy as np
from typing import Dict, List, Any, Optional, Union
import asyncio
from datetime import datetime, timedelta
import json
import re

from app.core.config import settings
from app.core.logging import logger

class AnalyticsEngine:
    """Advanced analytics engine for structured data queries"""
    
    def __init__(self):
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
            # Load sample data (in production, this would connect to actual data sources)
            data = await self._load_safety_data(context)
            
            # Apply filters
            filtered_data = self._apply_filters(data, plan.get("filters", []))
            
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
            
            execution_time = asyncio.get_event_loop().time() - start_time
            
            return {
                "data": results,
                "execution_time": execution_time,
                "row_count": len(filtered_data),
                "data_sources": ["smartsheet_incidents", "safety_reports"]
            }
            
        except Exception as e:
            logger.error(f"Query execution failed: {e}")
            raise
    
    async def _load_safety_data(self, context: Dict = None) -> pd.DataFrame:
        """Load safety data (mock implementation)"""
        # In production, this would connect to Smartsheet API and other data sources
        
        # Generate sample safety data
        np.random.seed(42)
        n_records = 1000
        
        departments = ['Manufacturing', 'Maintenance', 'Quality', 'Safety', 'Operations']
        incident_types = ['Near Miss', 'Minor Injury', 'Equipment Damage', 'Safety Violation', 'Major Incident']
        statuses = ['Open', 'In Progress', 'Resolved', 'Closed']
        
        data = {
            'incident_id': [f"INC-{i:04d}" for i in range(n_records)],
            'department': np.random.choice(departments, n_records),
            'incident_type': np.random.choice(incident_types, n_records),
            'status': np.random.choice(statuses, n_records),
            'severity': np.random.choice(['Low', 'Medium', 'High', 'Critical'], n_records),
            'reported_date': pd.date_range('2023-01-01', periods=n_records, freq='H'),
            'resolution_time_hours': np.random.exponential(24, n_records),
            'training_hours': np.random.gamma(2, 2, n_records),
            'cost_impact': np.random.lognormal(5, 1, n_records),
            'employees_affected': np.random.poisson(2, n_records) + 1
        }
        
        df = pd.DataFrame(data)
        logger.info(f"Loaded {len(df)} safety records")
        return df
    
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