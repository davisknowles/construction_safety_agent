import React, { useState, useEffect } from 'react'
import {
  Box,
  Paper,
  Typography,
  Card,
  CardContent,
  Grid,
  TextField,
  Button,
  Select,
  MenuItem,
  FormControl,
  InputLabel,
  Chip,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  CircularProgress,
  Alert,
  Accordion,
  AccordionSummary,
  AccordionDetails,
  List,
  ListItem,
  ListItemText,
  Tabs,
  Tab,
  Switch,
  FormControlLabel,
} from '@mui/material'
import {
  ExpandMore as ExpandMoreIcon,
  Analytics as AnalyticsIcon,
  TrendingUp as TrendingUpIcon,
  Download as DownloadIcon,
  FilterList as FilterIcon,
  Refresh as RefreshIcon,
} from '@mui/icons-material'
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  PieChart,
  Pie,
  Cell,
  LineChart,
  Line,
  ResponsiveContainer,
  ScatterPlot,
  Scatter,
} from 'recharts'

import { analyticsApi } from '../services/api'
import { AnalyticsResult, ChartData, QueryPlan } from '../types'

const COLORS = ['#0088FE', '#00C49F', '#FFBB28', '#FF8042', '#8884d8', '#82ca9d']

interface AnalyticsFilters {
  departments: string[]
  dateRange: { start: string; end: string }
  severity: string[]
  status: string[]
  metricType: string
}

const Analytics: React.FC = () => {
  const [analyticsQuery, setAnalyticsQuery] = useState('')
  const [result, setResult] = useState<AnalyticsResult | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [tabValue, setTabValue] = useState(0)
  const [availableMetrics, setAvailableMetrics] = useState<any>(null)
  const [filters, setFilters] = useState<AnalyticsFilters>({
    departments: [],
    dateRange: { start: '', end: '' },
    severity: [],
    status: [],
    metricType: 'incidents',
  })
  const [showAdvancedFilters, setShowAdvancedFilters] = useState(false)

  const departments = ['Manufacturing', 'Maintenance', 'Quality', 'Safety', 'Operations']
  const severityLevels = ['Low', 'Medium', 'High', 'Critical']
  const statusOptions = ['Open', 'In Progress', 'Resolved', 'Closed']
  const metricTypes = ['incidents', 'resolution_time', 'training_hours', 'compliance_rate']

  useEffect(() => {
    loadAvailableMetrics()
  }, [])

  const loadAvailableMetrics = async () => {
    try {
      const metrics = await analyticsApi.getAvailableMetrics()
      setAvailableMetrics(metrics)
    } catch (err) {
      console.error('Failed to load available metrics:', err)
    }
  }

  const handleAnalyticsQuery = async () => {
    if (!analyticsQuery.trim()) return

    setLoading(true)
    setError(null)
    setResult(null)

    try {
      const analyticsResult = await analyticsApi.executeQuery(
        analyticsQuery,
        {},
        filters,
        filters.dateRange.start ? filters.dateRange : undefined
      )
      setResult(analyticsResult)
      setTabValue(0) // Switch to results tab
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to execute analytics query')
    } finally {
      setLoading(false)
    }
  }

  const handlePresetQuery = async (query: string) => {
    setAnalyticsQuery(query)
    setLoading(true)
    setError(null)
    setResult(null)

    try {
      const analyticsResult = await analyticsApi.executeQuery(query, {}, filters)
      setResult(analyticsResult)
      setTabValue(0)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to execute preset query')
    } finally {
      setLoading(false)
    }
  }

  const handleMetricCalculation = async () => {
    setLoading(true)
    setError(null)

    try {
      const metricsResult = await analyticsApi.calculateMetrics(
        filters.metricType,
        filters.departments,
        {
          severity: filters.severity,
          status: filters.status,
          date_range: filters.dateRange.start ? filters.dateRange : undefined,
        }
      )
      
      // Convert metrics result to analytics result format
      const analyticsResult: AnalyticsResult = {
        query: `Calculate ${filters.metricType} metrics`,
        query_plan: {
          operation_type: 'metrics',
          aggregations: ['sum', 'mean'],
          filters: [],
          grouping: filters.departments,
          metrics: [filters.metricType],
        },
        results: {
          summary: `Calculated ${filters.metricType} metrics for ${filters.departments.length || 'all'} departments`,
          detailed_results: metricsResult,
          execution_time: 0.5,
          data_sources: ['smartsheet_incidents', 'safety_reports'],
          insights: [],
        },
        visualization_hints: {
          recommended_charts: ['bar_chart', 'pie_chart'],
          grouping: 'department',
        },
      }
      
      setResult(analyticsResult)
      setTabValue(0)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to calculate metrics')
    } finally {
      setLoading(false)
    }
  }

  const exportResults = () => {
    if (!result) return
    
    const dataStr = JSON.stringify(result, null, 2)
    const dataUri = 'data:application/json;charset=utf-8,'+ encodeURIComponent(dataStr)
    
    const exportFileDefaultName = `analytics_results_${new Date().toISOString().split('T')[0]}.json`
    
    const linkElement = document.createElement('a')
    linkElement.setAttribute('href', dataUri)
    linkElement.setAttribute('download', exportFileDefaultName)
    linkElement.click()
  }

  // Generate chart data from actual results
  const generateChartData = (): ChartData[] => {
    if (!result?.results?.detailed_results) return []
    
    // Extract data from the database_metrics in the results
    const detailedResults = result.results.detailed_results
    
    // Try to get department data
    if (detailedResults.database_metrics?.incidents?.incidents_by_department) {
      return Object.entries(detailedResults.database_metrics.incidents.incidents_by_department)
        .map(([name, value]) => ({
          name,
          value: typeof value === 'number' ? value : 0,
        }))
    }
    
    // Try to get data from overall results
    if (detailedResults.overall?.incidents?.by_severity) {
      return Object.entries(detailedResults.overall.incidents.by_severity)
        .map(([name, value]) => ({
          name,
          value: typeof value === 'number' ? value : 0,
        }))
    }
    
    // Try to get data from grouped results
    if (detailedResults.by_department) {
      return Object.entries(detailedResults.by_department)
        .map(([name, data]) => ({
          name,
          value: (data as any)?.incidents?.count || 0,
        }))
    }
    
    return []
  }

  const presetQueries = [
    'Calculate average incident resolution time by department',
    'Show monthly incident trends for the past 6 months',
    'Compare safety training completion rates across departments',
    'Analyze correlation between training hours and incident rates',
    'Generate compliance score breakdown by severity level',
    'Calculate incident frequency by day of week',
  ]

  return (
    <Box>
      <Typography variant="h4" component="h1" gutterBottom>
        Analytics Dashboard
      </Typography>
      <Typography variant="body1" color="textSecondary" paragraph>
        Perform advanced analytics on safety data with precise calculations and visualizations.
      </Typography>

      {/* Analytics Query Input */}
      <Paper sx={{ p: 3, mb: 3 }}>
        <Typography variant="h6" gutterBottom>
          Custom Analytics Query
        </Typography>
        <Grid container spacing={2} alignItems="center">
          <Grid item xs={12} md={8}>
            <TextField
              fullWidth
              value={analyticsQuery}
              onChange={(e) => setAnalyticsQuery(e.target.value)}
              placeholder="Enter analytical query (e.g., 'Calculate average resolution time by department')"
              variant="outlined"
              disabled={loading}
            />
          </Grid>
          <Grid item xs={12} md={4}>
            <Button
              fullWidth
              variant="contained"
              onClick={handleAnalyticsQuery}
              disabled={!analyticsQuery.trim() || loading}
              startIcon={loading ? <CircularProgress size={20} /> : <AnalyticsIcon />}
            >
              {loading ? 'Analyzing...' : 'Execute Query'}
            </Button>
          </Grid>
        </Grid>
      </Paper>

      {/* Advanced Filters */}
      <Accordion expanded={showAdvancedFilters} onChange={() => setShowAdvancedFilters(!showAdvancedFilters)}>
        <AccordionSummary expandIcon={<ExpandMoreIcon />}>
          <FilterIcon sx={{ mr: 1 }} />
          <Typography>Advanced Filters</Typography>
        </AccordionSummary>
        <AccordionDetails>
          <Grid container spacing={3}>
            <Grid item xs={12} sm={6} md={3}>
              <FormControl fullWidth>
                <InputLabel>Departments</InputLabel>
                <Select
                  multiple
                  value={filters.departments}
                  onChange={(e) => setFilters(prev => ({ ...prev, departments: e.target.value as string[] }))}
                  renderValue={(selected) => (
                    <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 0.5 }}>
                      {(selected as string[]).map((value) => (
                        <Chip key={value} label={value} size="small" />
                      ))}
                    </Box>
                  )}
                >
                  {departments.map((dept) => (
                    <MenuItem key={dept} value={dept}>
                      {dept}
                    </MenuItem>
                  ))}
                </Select>
              </FormControl>
            </Grid>
            
            <Grid item xs={12} sm={6} md={3}>
              <FormControl fullWidth>
                <InputLabel>Severity Levels</InputLabel>
                <Select
                  multiple
                  value={filters.severity}
                  onChange={(e) => setFilters(prev => ({ ...prev, severity: e.target.value as string[] }))}
                  renderValue={(selected) => (
                    <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 0.5 }}>
                      {(selected as string[]).map((value) => (
                        <Chip key={value} label={value} size="small" />
                      ))}
                    </Box>
                  )}
                >
                  {severityLevels.map((level) => (
                    <MenuItem key={level} value={level}>
                      {level}
                    </MenuItem>
                  ))}
                </Select>
              </FormControl>
            </Grid>
            
            <Grid item xs={12} sm={6} md={3}>
              <TextField
                fullWidth
                type="date"
                label="Start Date"
                InputLabelProps={{ shrink: true }}
                value={filters.dateRange.start}
                onChange={(e) => setFilters(prev => ({ 
                  ...prev, 
                  dateRange: { ...prev.dateRange, start: e.target.value }
                }))}
              />
            </Grid>
            
            <Grid item xs={12} sm={6} md={3}>
              <TextField
                fullWidth
                type="date"
                label="End Date"
                InputLabelProps={{ shrink: true }}
                value={filters.dateRange.end}
                onChange={(e) => setFilters(prev => ({ 
                  ...prev, 
                  dateRange: { ...prev.dateRange, end: e.target.value }
                }))}
              />
            </Grid>
            
            <Grid item xs={12} sm={6}>
              <FormControl fullWidth>
                <InputLabel>Metric Type</InputLabel>
                <Select
                  value={filters.metricType}
                  onChange={(e) => setFilters(prev => ({ ...prev, metricType: e.target.value }))}
                >
                  {metricTypes.map((type) => (
                    <MenuItem key={type} value={type}>
                      {type.replace('_', ' ').replace(/\b\w/g, l => l.toUpperCase())}
                    </MenuItem>
                  ))}
                </Select>
              </FormControl>
            </Grid>
            
            <Grid item xs={12} sm={6}>
              <Button
                fullWidth
                variant="outlined"
                onClick={handleMetricCalculation}
                startIcon={<TrendingUpIcon />}
                sx={{ height: '56px' }}
              >
                Calculate Metrics
              </Button>
            </Grid>
          </Grid>
        </AccordionDetails>
      </Accordion>

      {/* Error Display */}
      {error && (
        <Alert severity="error" sx={{ my: 2 }} onClose={() => setError(null)}>
          {error}
        </Alert>
      )}

      {/* Results */}
      <Paper sx={{ mt: 3 }}>
        <Tabs value={tabValue} onChange={(_, newValue) => setTabValue(newValue)}>
          <Tab label="Results" />
          <Tab label="Preset Queries" />
          <Tab label="Available Metrics" />
        </Tabs>

        {/* Results Tab */}
        {tabValue === 0 && (
          <Box sx={{ p: 3 }}>
            {result ? (
              <Box>
                {/* Query Summary */}
                <Card sx={{ mb: 3 }}>
                  <CardContent>
                    <Box display="flex" justifyContent="space-between" alignItems="flex-start">
                      <Box>
                        <Typography variant="h6" gutterBottom>
                          Query: "{result.query}"
                        </Typography>
                        <Box display="flex" gap={1} mb={2}>
                          <Chip label={`${result.results.execution_time.toFixed(2)}s`} size="small" />
                          <Chip label={`${result.results.data_sources.length} sources`} size="small" />
                        </Box>
                        <Typography variant="body2" color="textSecondary">
                          {result.results.summary}
                        </Typography>
                      </Box>
                      <Button
                        variant="outlined"
                        startIcon={<DownloadIcon />}
                        onClick={exportResults}
                      >
                        Export
                      </Button>
                    </Box>
                  </CardContent>
                </Card>

                {/* Visualizations */}
                <Grid container spacing={3} mb={3}>
                  {result.visualization_hints?.recommended_charts?.includes('bar_chart') && (
                    <Grid item xs={12} md={6}>
                      <Card>
                        <CardContent>
                          <Typography variant="h6" gutterBottom>
                            Department Analysis
                          </Typography>
                          <ResponsiveContainer width="100%" height={300}>
                            <BarChart data={generateChartData()}>
                              <CartesianGrid strokeDasharray="3 3" />
                              <XAxis dataKey="name" />
                              <YAxis />
                              <Tooltip />
                              <Bar dataKey="value" fill={COLORS[0]} />
                            </BarChart>
                          </ResponsiveContainer>
                        </CardContent>
                      </Card>
                    </Grid>
                  )}

                  {result.visualization_hints?.recommended_charts?.includes('pie_chart') && (
                    <Grid item xs={12} md={6}>
                      <Card>
                        <CardContent>
                          <Typography variant="h6" gutterBottom>
                            Distribution Analysis
                          </Typography>
                          <ResponsiveContainer width="100%" height={300}>
                            <PieChart>
                              <Pie
                                data={generateChartData()}
                                cx="50%"
                                cy="50%"
                                outerRadius={80}
                                fill="#8884d8"
                                dataKey="value"
                                label={({ name, percent }: { name: string; percent: number }) => `${name} ${(percent * 100).toFixed(0)}%`}
                              >
                                {generateChartData().map((_, index) => (
                                  <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                                ))}
                              </Pie>
                              <Tooltip />
                            </PieChart>
                          </ResponsiveContainer>
                        </CardContent>
                      </Card>
                    </Grid>
                  )}
                </Grid>

                {/* Insights */}
                {result.results.insights && result.results.insights.length > 0 && (
                  <Card sx={{ mb: 3 }}>
                    <CardContent>
                      <Typography variant="h6" gutterBottom>
                        Key Insights
                      </Typography>
                      <List>
                        {result.results.insights.map((insight, index) => (
                          <ListItem key={index}>
                            <ListItemText primary={insight} />
                          </ListItem>
                        ))}
                      </List>
                    </CardContent>
                  </Card>
                )}

                {/* Raw Data */}
                <Card>
                  <CardContent>
                    <Typography variant="h6" gutterBottom>
                      Detailed Results
                    </Typography>
                    <TableContainer>
                      <Table size="small">
                        <TableHead>
                          <TableRow>
                            <TableCell>Metric</TableCell>
                            <TableCell>Value</TableCell>
                            <TableCell>Details</TableCell>
                          </TableRow>
                        </TableHead>
                        <TableBody>
                          <TableRow>
                            <TableCell>Execution Time</TableCell>
                            <TableCell>{result.results.execution_time}s</TableCell>
                            <TableCell>Query processing duration</TableCell>
                          </TableRow>
                          <TableRow>
                            <TableCell>Data Sources</TableCell>
                            <TableCell>{result.results.data_sources.length}</TableCell>
                            <TableCell>{result.results.data_sources.join(', ')}</TableCell>
                          </TableRow>
                          <TableRow>
                            <TableCell>Insights Generated</TableCell>
                            <TableCell>{result.results.insights?.length || 0}</TableCell>
                            <TableCell>Automated analysis insights</TableCell>
                          </TableRow>
                        </TableBody>
                      </Table>
                    </TableContainer>
                  </CardContent>
                </Card>
              </Box>
            ) : (
              <Box textAlign="center" py={4}>
                <AnalyticsIcon sx={{ fontSize: 64, color: 'text.secondary', mb: 2 }} />
                <Typography variant="h6" color="textSecondary">
                  No results yet
                </Typography>
                <Typography variant="body2" color="textSecondary">
                  Execute an analytics query to see results here
                </Typography>
              </Box>
            )}
          </Box>
        )}

        {/* Preset Queries Tab */}
        {tabValue === 1 && (
          <Box sx={{ p: 3 }}>
            <Typography variant="h6" gutterBottom>
              Preset Analytics Queries
            </Typography>
            <Typography variant="body2" color="textSecondary" paragraph>
              Click on any preset query to execute it with current filters.
            </Typography>
            <Grid container spacing={2}>
              {presetQueries.map((query, index) => (
                <Grid item xs={12} sm={6} key={index}>
                  <Card
                    sx={{ cursor: 'pointer', '&:hover': { backgroundColor: 'action.hover' } }}
                    onClick={() => handlePresetQuery(query)}
                  >
                    <CardContent>
                      <Typography variant="body1">{query}</Typography>
                    </CardContent>
                  </Card>
                </Grid>
              ))}
            </Grid>
          </Box>
        )}

        {/* Available Metrics Tab */}
        {tabValue === 2 && (
          <Box sx={{ p: 3 }}>
            <Typography variant="h6" gutterBottom>
              Available Metrics & Data Sources
            </Typography>
            {availableMetrics ? (
              <Grid container spacing={3}>
                <Grid item xs={12} md={6}>
                  <Typography variant="subtitle1" gutterBottom>
                    Safety Metrics
                  </Typography>
                  <List>
                    <ListItem>
                      <ListItemText primary="Incident Count" secondary="Total number of safety incidents" />
                    </ListItem>
                    <ListItem>
                      <ListItemText primary="Resolution Time" secondary="Average time to resolve incidents" />
                    </ListItem>
                    <ListItem>
                      <ListItemText primary="Training Hours" secondary="Total and average training completion" />
                    </ListItem>
                    <ListItem>
                      <ListItemText primary="Compliance Rate" secondary="Safety compliance percentage" />
                    </ListItem>
                  </List>
                </Grid>
                <Grid item xs={12} md={6}>
                  <Typography variant="subtitle1" gutterBottom>
                    Available Dimensions
                  </Typography>
                  <List>
                    <ListItem>
                      <ListItemText primary="Department" secondary="Manufacturing, Maintenance, Quality, etc." />
                    </ListItem>
                    <ListItem>
                      <ListItemText primary="Severity" secondary="Low, Medium, High, Critical" />
                    </ListItem>
                    <ListItem>
                      <ListItemText primary="Time Period" secondary="Daily, Weekly, Monthly, Quarterly" />
                    </ListItem>
                    <ListItem>
                      <ListItemText primary="Status" secondary="Open, In Progress, Resolved, Closed" />
                    </ListItem>
                  </List>
                </Grid>
              </Grid>
            ) : (
              <CircularProgress />
            )}
          </Box>
        )}
      </Paper>
    </Box>
  )
}

export default Analytics