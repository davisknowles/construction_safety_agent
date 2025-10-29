// Core types for the Safety Agent application

export interface QueryResult {
  query: string
  query_type: 'conversational' | 'analytical' | 'hybrid'
  engine_used: string
  result: any
  metadata: {
    intent_analysis: QueryIntent
    user_context?: any
  }
  processing_time: number
  confidence: number
}

export interface QueryIntent {
  query_type: 'conversational' | 'analytical' | 'hybrid'
  confidence: number
  reasoning: string
  suggested_engine: string
  extracted_entities: {
    time_periods: string[]
    departments: string[]
    metrics: string[]
    safety_terms: string[]
  }
}

export interface AnalyticsResult {
  query: string
  query_plan: QueryPlan
  results: {
    summary: string
    detailed_results: any
    execution_time: number
    data_sources: string[]
    insights: string[]
  }
  visualization_hints: VisualizationHints
}

export interface QueryPlan {
  operation_type: string
  aggregations: string[]
  filters: QueryFilter[]
  grouping: string[]
  time_range?: string[]
  metrics: string[]
  sorting?: string
  time_grouping?: string
}

export interface QueryFilter {
  field: string
  operator: 'in' | 'equals' | 'greater_than' | 'less_than' | 'in_range'
  values: any[]
}

export interface VisualizationHints {
  recommended_charts: string[]
  x_axis?: string
  y_axis?: string
  grouping?: string
}

export interface SafetyIncident {
  incident_id: string
  reported_date: string
  department: string
  incident_type: string
  severity: 'Low' | 'Medium' | 'High' | 'Critical'
  status: 'Open' | 'In Progress' | 'Resolved' | 'Closed'
  description: string
  resolution_notes?: string
  assignee?: string
  resolution_time_hours?: number
  employees_affected?: number
  cost_impact?: number
}

export interface TrainingRecord {
  employee_id: string
  employee_name: string
  course_name: string
  completion_date: string
  training_hours: number
  department: string
  certification_type?: string
  expiry_date?: string
}

export interface SafetyAudit {
  audit_id: string
  audit_date: string
  department: string
  auditor: string
  compliance_score: number
  findings: string
  action_items: string
  followup_date?: string
}

export interface SmartsheetInfo {
  id: string
  name: string
  access_level: string
  created_at?: string
  modified_at?: string
  row_count: number
  column_count: number
}

export interface SyncStatus {
  service_initialized: boolean
  last_sync_times: Record<string, string>
  cached_sheets: string[]
  total_cached_records: number
}

export interface DashboardMetrics {
  total_incidents: number
  open_incidents: number
  high_priority_incidents: number
  average_resolution_time: number
  incidents_by_department: Record<string, number>
  incidents_by_severity: Record<string, number>
  training_completion_rate: number
  upcoming_trainings: number
  compliance_score: number
  recent_audits: number
}

export interface DashboardApiResponse {
  summary: {
    total_incidents?: number
    open_incidents?: number
    high_priority_incidents?: number
    avg_resolution_time?: number
    department_breakdown?: Record<string, number>
    severity_distribution?: Record<string, number>
    training_completion_rate?: number
    upcoming_trainings?: number
    compliance_score?: number
    recent_audits?: number
    monthly_trends?: Record<string, number>
  }
  last_updated: string
  data_sources: string[]
}

export interface ChartData {
  name: string
  value: number
  [key: string]: any
}

export interface TimeSeriesData {
  date: string
  incidents: number
  training_hours: number
  compliance_score: number
  [key: string]: any
}

export interface ServiceHealth {
  status: 'healthy' | 'degraded' | 'error'
  services: Record<string, boolean>
  timestamp?: number
}