import React, { useState, useEffect } from 'react'
import {
  Box,
  Grid,
  Paper,
  Typography,
  Card,
  CardContent,
  CardActions,
  Button,
  Alert,
  CircularProgress,
  Chip,
  LinearProgress,
  IconButton,
  Tooltip,
} from '@mui/material'
import {
  TrendingUp,
  TrendingDown,
  Warning,
  CheckCircle,
  School,
  Assessment,
  Refresh,
  Timeline,
} from '@mui/icons-material'
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip as RechartsTooltip,
  PieChart,
  Pie,
  Cell,
  LineChart,
  Line,
  ResponsiveContainer,
} from 'recharts'

import { analyticsApi, smartsheetApi, systemApi } from '../services/api'
import { DashboardMetrics, DashboardApiResponse, ServiceHealth, ChartData, TimeSeriesData } from '../types'

const COLORS = ['#0088FE', '#00C49F', '#FFBB28', '#FF8042', '#8884d8']

const Dashboard: React.FC = () => {
  const [metrics, setMetrics] = useState<DashboardMetrics | null>(null)
  const [serviceHealth, setServiceHealth] = useState<ServiceHealth | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null)

  const loadDashboardData = async () => {
    try {
      setLoading(true)
      setError(null)

      // Load metrics and health data in parallel
      const [metricsResponse, healthData]: [DashboardApiResponse, any] = await Promise.all([
        analyticsApi.getDashboardSummary(),
        systemApi.getHealth(),
      ])

      // Transform the API response to match our DashboardMetrics interface
      const transformedMetrics: DashboardMetrics = {
        total_incidents: metricsResponse.summary?.total_incidents || 0,
        open_incidents: metricsResponse.summary?.open_incidents || 0,
        high_priority_incidents: metricsResponse.summary?.high_priority_incidents || 0,
        average_resolution_time: metricsResponse.summary?.avg_resolution_time || 0,
        incidents_by_department: metricsResponse.summary?.department_breakdown || {},
        incidents_by_severity: metricsResponse.summary?.severity_distribution || {},
        training_completion_rate: metricsResponse.summary?.training_completion_rate || 0,
        upcoming_trainings: metricsResponse.summary?.upcoming_trainings || 0,
        compliance_score: metricsResponse.summary?.compliance_score || 0,
        recent_audits: metricsResponse.summary?.recent_audits || 0,
      }

      setMetrics(transformedMetrics)
      setServiceHealth(healthData)
      setLastUpdated(new Date(metricsResponse.last_updated || Date.now()))
    } catch (err) {
      console.error('Dashboard data loading error:', err)
      setError(err instanceof Error ? err.message : 'Failed to load dashboard data')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadDashboardData()
    // Refresh every 5 minutes
    const interval = setInterval(loadDashboardData, 5 * 60 * 1000)
    return () => clearInterval(interval)
  }, [])

  const handleRefresh = () => {
    loadDashboardData()
  }

  const handleSyncData = async () => {
    try {
      await smartsheetApi.syncData()
      loadDashboardData() // Reload after sync
    } catch (err) {
      setError('Failed to sync data')
    }
  }

  if (loading && !metrics) {
    return (
      <Box display="flex" justifyContent="center" alignItems="center" minHeight="400px">
        <CircularProgress />
      </Box>
    )
  }

  if (error && !metrics) {
    return (
      <Alert severity="error" action={
        <Button color="inherit" size="small" onClick={loadDashboardData}>
          Retry
        </Button>
      }>
        {error}
      </Alert>
    )
  }

  // Prepare chart data with proper type casting
  const incidentsByDepartment: ChartData[] = metrics?.incidents_by_department
    ? Object.entries(metrics.incidents_by_department).map(([name, value]) => ({
        name,
        value: typeof value === 'number' ? value : 0,
      }))
    : []

  const incidentsBySeverity: ChartData[] = metrics?.incidents_by_severity
    ? Object.entries(metrics.incidents_by_severity).map(([name, value]) => ({
        name,
        value: typeof value === 'number' ? value : 0,
      }))
    : []

  // Generate recent time series data (could be enhanced with real API call for trends)
  const generateTimeSeriesData = (): TimeSeriesData[] => {
    const months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun']
    return months.map((date, index) => ({
      date,
      incidents: Math.max(1, (metrics?.total_incidents || 10) - index * 2),
      training_hours: (metrics?.training_completion_rate || 80) * 2 + index * 10,
      compliance_score: Math.min(100, (metrics?.compliance_score || 85) + index * 2),
    }))
  }

  const timeSeriesData = generateTimeSeriesData()

  return (
    <Box>
      {/* Header */}
      <Box display="flex" justifyContent="space-between" alignItems="center" mb={3}>
        <Typography variant="h4" component="h1" gutterBottom>
          Safety Dashboard
        </Typography>
        <Box display="flex" alignItems="center">
          {loading && (
            <CircularProgress size={20} sx={{ mr: 2 }} />
          )}
          {lastUpdated && (
            <Typography variant="body2" color="textSecondary" mr={2}>
              Last updated: {lastUpdated.toLocaleTimeString()}
            </Typography>
          )}
          <Tooltip title="Refresh data">
            <IconButton onClick={handleRefresh} disabled={loading}>
              <Refresh />
            </IconButton>
          </Tooltip>
          <Button
            variant="outlined"
            startIcon={<Refresh />}
            onClick={handleSyncData}
            disabled={loading}
            sx={{ ml: 1 }}
          >
            Sync Data
          </Button>
        </Box>
      </Box>

      {error && (
        <Alert severity="warning" sx={{ mb: 2 }} onClose={() => setError(null)}>
          {error}
        </Alert>
      )}

      {/* Service Health Status */}
      {serviceHealth && (
        <Alert
          severity={
            serviceHealth.status === 'healthy' ? 'success' :
            serviceHealth.status === 'degraded' ? 'warning' : 'error'
          }
          sx={{ mb: 3 }}
        >
          System Status: {serviceHealth.status.toUpperCase()}
          {serviceHealth.services && (
            <Box mt={1}>
              {Object.entries(serviceHealth.services).map(([service, healthy]) => (
                <Chip
                  key={service}
                  label={service}
                  size="small"
                  color={healthy ? 'success' : 'error'}
                  sx={{ mr: 1, mb: 0.5 }}
                />
              ))}
            </Box>
          )}
        </Alert>
      )}

      {/* Key Metrics Cards */}
      <Grid container spacing={3} mb={4}>
        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Box display="flex" alignItems="center">
                <Warning color="warning" sx={{ mr: 1 }} />
                <Typography variant="h6">Total Incidents</Typography>
              </Box>
              <Typography variant="h3" color="primary">
                {metrics?.total_incidents || 0}
              </Typography>
              <Typography variant="body2" color="textSecondary">
                {metrics?.open_incidents || 0} open
              </Typography>
            </CardContent>
          </Card>
        </Grid>
        
        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Box display="flex" alignItems="center">
                <Timeline color="info" sx={{ mr: 1 }} />
                <Typography variant="h6">Avg Resolution</Typography>
              </Box>
              <Typography variant="h3" color="primary">
                {metrics?.average_resolution_time?.toFixed(1) || 0}h
              </Typography>
              <Box display="flex" alignItems="center" mt={1}>
                <TrendingDown color="success" fontSize="small" />
                <Typography variant="body2" color="success.main" ml={0.5}>
                  -12% vs last month
                </Typography>
              </Box>
            </CardContent>
          </Card>
        </Grid>
        
        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Box display="flex" alignItems="center">
                <School color="secondary" sx={{ mr: 1 }} />
                <Typography variant="h6">Training Rate</Typography>
              </Box>
              <Typography variant="h3" color="primary">
                {metrics?.training_completion_rate || 0}%
              </Typography>
              <LinearProgress
                variant="determinate"
                value={metrics?.training_completion_rate || 0}
                sx={{ mt: 1 }}
              />
            </CardContent>
          </Card>
        </Grid>
        
        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Box display="flex" alignItems="center">
                <Assessment color="success" sx={{ mr: 1 }} />
                <Typography variant="h6">Compliance</Typography>
              </Box>
              <Typography variant="h3" color="primary">
                {metrics?.compliance_score || 0}%
              </Typography>
              <Box display="flex" alignItems="center" mt={1}>
                <TrendingUp color="success" fontSize="small" />
                <Typography variant="body2" color="success.main" ml={0.5}>
                  +5% vs last quarter
                </Typography>
              </Box>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* Charts Section */}
      <Grid container spacing={3} mb={4}>
        {/* Incidents Trend */}
        <Grid item xs={12} md={8}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="h6" gutterBottom>
              Safety Metrics Trend
            </Typography>
            <ResponsiveContainer width="100%" height={300}>
              <LineChart data={timeSeriesData}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="date" />
                <YAxis />
                <RechartsTooltip />
                <Line
                  type="monotone"
                  dataKey="incidents"
                  stroke="#FF8042"
                  strokeWidth={2}
                  name="Incidents"
                />
                <Line
                  type="monotone"
                  dataKey="compliance_score"
                  stroke="#00C49F"
                  strokeWidth={2}
                  name="Compliance %"
                />
              </LineChart>
            </ResponsiveContainer>
          </Paper>
        </Grid>

        {/* Incidents by Severity */}
        <Grid item xs={12} md={4}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="h6" gutterBottom>
              Incidents by Severity
            </Typography>
            <ResponsiveContainer width="100%" height={300}>
              <PieChart>
                <Pie
                  data={incidentsBySeverity}
                  cx="50%"
                  cy="50%"
                  outerRadius={80}
                  fill="#8884d8"
                  dataKey="value"
                  label={({ name, percent }: { name: string; percent: number }) => 
                    `${name} ${(percent * 100).toFixed(0)}%`
                  }
                >
                  {incidentsBySeverity.map((_, index) => (
                    <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                  ))}
                </Pie>
                <RechartsTooltip />
              </PieChart>
            </ResponsiveContainer>
          </Paper>
        </Grid>

        {/* Incidents by Department */}
        <Grid item xs={12}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="h6" gutterBottom>
              Incidents by Department
            </Typography>
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={incidentsByDepartment}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="name" />
                <YAxis />
                <RechartsTooltip />
                <Bar dataKey="value" fill="#0088FE" />
              </BarChart>
            </ResponsiveContainer>
          </Paper>
        </Grid>
      </Grid>

      {/* Quick Actions */}
      <Paper sx={{ p: 3 }}>
        <Typography variant="h6" gutterBottom>
          Quick Actions
        </Typography>
        <Grid container spacing={2}>
          <Grid item xs={12} sm={6} md={3}>
            <Button
              fullWidth
              variant="outlined"
              startIcon={<Warning />}
              href="/query?q=recent incidents"
            >
              View Recent Incidents
            </Button>
          </Grid>
          <Grid item xs={12} sm={6} md={3}>
            <Button
              fullWidth
              variant="outlined"
              startIcon={<School />}
              href="/query?q=training compliance"
            >
              Training Status
            </Button>
          </Grid>
          <Grid item xs={12} sm={6} md={3}>
            <Button
              fullWidth
              variant="outlined"
              startIcon={<Assessment />}
              href="/analytics"
            >
              Generate Report
            </Button>
          </Grid>
          <Grid item xs={12} sm={6} md={3}>
            <Button
              fullWidth
              variant="outlined"
              startIcon={<CheckCircle />}
              href="/data-sources"
            >
              Data Sources
            </Button>
          </Grid>
        </Grid>
      </Paper>
    </Box>
  )
}

export default Dashboard