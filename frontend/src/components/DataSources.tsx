import React, { useState, useEffect } from 'react'
import {
  Box,
  Paper,
  Typography,
  Card,
  CardContent,
  CardActions,
  Button,
  Grid,
  Alert,
  CircularProgress,
  Chip,
  LinearProgress,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  List,
  ListItem,
  ListItemText,
  ListItemIcon,
  Divider,
  IconButton,
  Tooltip,
  Tab,
  Tabs,
} from '@mui/material'
import {
  Refresh as RefreshIcon,
  Sync as SyncIcon,
  CheckCircle as CheckCircleIcon,
  Error as ErrorIcon,
  Warning as WarningIcon,
  Info as InfoIcon,
  Storage as StorageIcon,
  CloudSync as CloudSyncIcon,
  Timeline as TimelineIcon,
  Visibility as ViewIcon,
  Settings as SettingsIcon,
} from '@mui/icons-material'

import { smartsheetApi, systemApi } from '../services/api'
import { SmartsheetInfo, SyncStatus, ServiceHealth } from '../types'

const DataSources: React.FC = () => {
  const [sheets, setSheets] = useState<SmartsheetInfo[]>([])
  const [syncStatus, setSyncStatus] = useState<SyncStatus | null>(null)
  const [serviceHealth, setServiceHealth] = useState<ServiceHealth | null>(null)
  const [loading, setLoading] = useState(true)
  const [syncing, setSyncing] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [selectedSheet, setSelectedSheet] = useState<SmartsheetInfo | null>(null)
  const [sheetDetailsOpen, setSheetDetailsOpen] = useState(false)
  const [tabValue, setTabValue] = useState(0)

  useEffect(() => {
    loadDataSources()
    // Refresh every 30 seconds
    const interval = setInterval(loadDataSources, 30000)
    return () => clearInterval(interval)
  }, [])

  const loadDataSources = async () => {
    try {
      setLoading(true)
      setError(null)

      const [sheetsData, statusData, healthData] = await Promise.all([
        smartsheetApi.listSheets(),
        smartsheetApi.getSyncStatus(),
        smartsheetApi.getHealth(),
      ])

      setSheets(sheetsData)
      setSyncStatus(statusData)
      setServiceHealth(healthData)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load data sources')
    } finally {
      setLoading(false)
    }
  }

  const handleSyncAll = async () => {
    try {
      setSyncing(true)
      setError(null)
      
      await smartsheetApi.syncData()
      
      // Reload data after sync
      await loadDataSources()
      
      // Show success message (you could add a success state)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to sync data')
    } finally {
      setSyncing(false)
    }
  }

  const handleSyncSheet = async (sheetId: string) => {
    try {
      setSyncing(true)
      await smartsheetApi.syncData([sheetId])
      await loadDataSources()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to sync sheet')
    } finally {
      setSyncing(false)
    }
  }

  const handleViewSheetDetails = async (sheet: SmartsheetInfo) => {
    try {
      const detailsData = await smartsheetApi.getSheetInfo(sheet.id)
      setSelectedSheet(detailsData)
      setSheetDetailsOpen(true)
    } catch (err) {
      setError('Failed to load sheet details')
    }
  }

  const getHealthStatusIcon = (status: string) => {
    switch (status) {
      case 'healthy':
        return <CheckCircleIcon color="success" />
      case 'degraded':
        return <WarningIcon color="warning" />
      case 'error':
        return <ErrorIcon color="error" />
      default:
        return <InfoIcon color="info" />
    }
  }

  const getHealthStatusColor = (status: string) => {
    switch (status) {
      case 'healthy':
        return 'success'
      case 'degraded':
        return 'warning'
      case 'error':
        return 'error'
      default:
        return 'info'
    }
  }

  const formatLastSync = (timestamp: string) => {
    if (!timestamp) return 'Never'
    const date = new Date(timestamp)
    return date.toLocaleString()
  }

  if (loading) {
    return (
      <Box display="flex" justifyContent="center" alignItems="center" minHeight="400px">
        <CircularProgress />
      </Box>
    )
  }

  return (
    <Box>
      <Box display="flex" justifyContent="space-between" alignItems="center" mb={3}>
        <Box>
          <Typography variant="h4" component="h1" gutterBottom>
            Data Sources
          </Typography>
          <Typography variant="body1" color="textSecondary">
            Manage and monitor Smartsheet data synchronization and system health.
          </Typography>
        </Box>
        <Box>
          <Tooltip title="Refresh data">
            <IconButton onClick={loadDataSources} disabled={loading || syncing}>
              <RefreshIcon />
            </IconButton>
          </Tooltip>
          <Button
            variant="contained"
            startIcon={syncing ? <CircularProgress size={20} /> : <SyncIcon />}
            onClick={handleSyncAll}
            disabled={syncing}
            sx={{ ml: 1 }}
          >
            {syncing ? 'Syncing...' : 'Sync All'}
          </Button>
        </Box>
      </Box>

      {error && (
        <Alert severity="error" sx={{ mb: 3 }} onClose={() => setError(null)}>
          {error}
        </Alert>
      )}

      {/* System Health Overview */}
      {serviceHealth && (
        <Alert
          severity={getHealthStatusColor(serviceHealth.status) as any}
          icon={getHealthStatusIcon(serviceHealth.status)}
          sx={{ mb: 3 }}
        >
          <Box>
            <Typography variant="subtitle1">
              Smartsheet Service Status: {serviceHealth.status.toUpperCase()}
            </Typography>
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
          </Box>
        </Alert>
      )}

      {/* Sync Status Summary */}
      {syncStatus && (
        <Card sx={{ mb: 3 }}>
          <CardContent>
            <Grid container spacing={3}>
              <Grid item xs={12} sm={6} md={3}>
                <Box textAlign="center">
                  <StorageIcon sx={{ fontSize: 40, color: 'primary.main', mb: 1 }} />
                  <Typography variant="h4" color="primary">
                    {syncStatus.cached_sheets?.length || 0}
                  </Typography>
                  <Typography variant="body2" color="textSecondary">
                    Cached Sheets
                  </Typography>
                </Box>
              </Grid>
              <Grid item xs={12} sm={6} md={3}>
                <Box textAlign="center">
                  <CloudSyncIcon sx={{ fontSize: 40, color: 'secondary.main', mb: 1 }} />
                  <Typography variant="h4" color="secondary">
                    {syncStatus.total_cached_records || 0}
                  </Typography>
                  <Typography variant="body2" color="textSecondary">
                    Total Records
                  </Typography>
                </Box>
              </Grid>
              <Grid item xs={12} sm={6} md={3}>
                <Box textAlign="center">
                  <TimelineIcon sx={{ fontSize: 40, color: 'success.main', mb: 1 }} />
                  <Typography variant="h4" color="success.main">
                    {Object.keys(syncStatus.last_sync_times || {}).length}
                  </Typography>
                  <Typography variant="body2" color="textSecondary">
                    Synced Sheets
                  </Typography>
                </Box>
              </Grid>
              <Grid item xs={12} sm={6} md={3}>
                <Box textAlign="center">
                  <CheckCircleIcon sx={{ fontSize: 40, color: 'info.main', mb: 1 }} />
                  <Typography variant="h4" color="info.main">
                    {syncStatus.service_initialized ? 'ON' : 'OFF'}
                  </Typography>
                  <Typography variant="body2" color="textSecondary">
                    Service Status
                  </Typography>
                </Box>
              </Grid>
            </Grid>
          </CardContent>
        </Card>
      )}

      {/* Tabs for different views */}
      <Paper>
        <Tabs value={tabValue} onChange={(_, newValue) => setTabValue(newValue)}>
          <Tab label="Smartsheet Sources" />
          <Tab label="Sync History" />
          <Tab label="Data Mapping" />
        </Tabs>

        {/* Smartsheet Sources Tab */}
        {tabValue === 0 && (
          <Box sx={{ p: 3 }}>
            <Grid container spacing={3}>
              {sheets.map((sheet) => (
                <Grid item xs={12} md={6} lg={4} key={sheet.id}>
                  <Card sx={{ height: '100%' }}>
                    <CardContent>
                      <Box display="flex" justifyContent="space-between" alignItems="flex-start" mb={2}>
                        <Typography variant="h6" component="h3">
                          {sheet.name}
                        </Typography>
                        <Chip
                          label={sheet.access_level}
                          size="small"
                          color={sheet.access_level === 'EDITOR' ? 'success' : 'default'}
                        />
                      </Box>
                      
                      <Box mb={2}>
                        <Typography variant="body2" color="textSecondary" gutterBottom>
                          Rows: {sheet.row_count} • Columns: {sheet.column_count}
                        </Typography>
                        <Typography variant="body2" color="textSecondary">
                          Last Modified: {sheet.modified_at ? new Date(sheet.modified_at).toLocaleDateString() : 'Unknown'}
                        </Typography>
                      </Box>

                      {syncStatus?.last_sync_times?.[sheet.id] && (
                        <Box mb={2}>
                          <Typography variant="body2" color="textSecondary">
                            Last Sync: {formatLastSync(syncStatus.last_sync_times[sheet.id])}
                          </Typography>
                          <LinearProgress 
                            variant="determinate" 
                            value={100} 
                            sx={{ mt: 1, height: 4, borderRadius: 2 }}
                          />
                        </Box>
                      )}
                    </CardContent>
                    
                    <CardActions>
                      <Button
                        size="small"
                        startIcon={<ViewIcon />}
                        onClick={() => handleViewSheetDetails(sheet)}
                      >
                        View Details
                      </Button>
                      <Button
                        size="small"
                        startIcon={<SyncIcon />}
                        onClick={() => handleSyncSheet(sheet.id)}
                        disabled={syncing}
                      >
                        Sync
                      </Button>
                    </CardActions>
                  </Card>
                </Grid>
              ))}
            </Grid>

            {sheets.length === 0 && (
              <Box textAlign="center" py={6}>
                <StorageIcon sx={{ fontSize: 64, color: 'text.secondary', mb: 2 }} />
                <Typography variant="h6" color="textSecondary" gutterBottom>
                  No Smartsheet sources found
                </Typography>
                <Typography variant="body2" color="textSecondary">
                  Check your Smartsheet access token and permissions.
                </Typography>
              </Box>
            )}
          </Box>
        )}

        {/* Sync History Tab */}
        {tabValue === 1 && (
          <Box sx={{ p: 3 }}>
            <Typography variant="h6" gutterBottom>
              Synchronization History
            </Typography>
            
            {syncStatus?.last_sync_times ? (
              <TableContainer>
                <Table>
                  <TableHead>
                    <TableRow>
                      <TableCell>Sheet ID</TableCell>
                      <TableCell>Sheet Name</TableCell>
                      <TableCell>Last Sync Time</TableCell>
                      <TableCell>Status</TableCell>
                      <TableCell>Actions</TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {Object.entries(syncStatus.last_sync_times).map(([sheetId, timestamp]) => {
                      const sheet = sheets.find(s => s.id === sheetId)
                      return (
                        <TableRow key={sheetId}>
                          <TableCell>{sheetId}</TableCell>
                          <TableCell>{sheet?.name || 'Unknown'}</TableCell>
                          <TableCell>{formatLastSync(timestamp)}</TableCell>
                          <TableCell>
                            <Chip label="Synced" color="success" size="small" />
                          </TableCell>
                          <TableCell>
                            <Button
                              size="small"
                              onClick={() => handleSyncSheet(sheetId)}
                              disabled={syncing}
                            >
                              Re-sync
                            </Button>
                          </TableCell>
                        </TableRow>
                      )
                    })}
                  </TableBody>
                </Table>
              </TableContainer>
            ) : (
              <Alert severity="info">
                No sync history available. Perform a sync to see history.
              </Alert>
            )}
          </Box>
        )}

        {/* Data Mapping Tab */}
        {tabValue === 2 && (
          <Box sx={{ p: 3 }}>
            <Typography variant="h6" gutterBottom>
              Data Field Mappings
            </Typography>
            <Typography variant="body2" color="textSecondary" paragraph>
              This shows how Smartsheet columns are mapped to system fields.
            </Typography>
            
            <Grid container spacing={3}>
              <Grid item xs={12} md={4}>
                <Typography variant="subtitle1" gutterBottom>
                  Safety Incidents
                </Typography>
                <List dense>
                  <ListItem>
                    <ListItemIcon><SettingsIcon fontSize="small" /></ListItemIcon>
                    <ListItemText primary="Incident ID → incident_id" />
                  </ListItem>
                  <ListItem>
                    <ListItemIcon><SettingsIcon fontSize="small" /></ListItemIcon>
                    <ListItemText primary="Date Reported → reported_date" />
                  </ListItem>
                  <ListItem>
                    <ListItemIcon><SettingsIcon fontSize="small" /></ListItemIcon>
                    <ListItemText primary="Department → department" />
                  </ListItem>
                  <ListItem>
                    <ListItemIcon><SettingsIcon fontSize="small" /></ListItemIcon>
                    <ListItemText primary="Severity → severity" />
                  </ListItem>
                </List>
              </Grid>
              
              <Grid item xs={12} md={4}>
                <Typography variant="subtitle1" gutterBottom>
                  Training Records
                </Typography>
                <List dense>
                  <ListItem>
                    <ListItemIcon><SettingsIcon fontSize="small" /></ListItemIcon>
                    <ListItemText primary="Employee ID → employee_id" />
                  </ListItem>
                  <ListItem>
                    <ListItemIcon><SettingsIcon fontSize="small" /></ListItemIcon>
                    <ListItemText primary="Course Name → course_name" />
                  </ListItem>
                  <ListItem>
                    <ListItemIcon><SettingsIcon fontSize="small" /></ListItemIcon>
                    <ListItemText primary="Hours → training_hours" />
                  </ListItem>
                  <ListItem>
                    <ListItemIcon><SettingsIcon fontSize="small" /></ListItemIcon>
                    <ListItemText primary="Department → department" />
                  </ListItem>
                </List>
              </Grid>
              
              <Grid item xs={12} md={4}>
                <Typography variant="subtitle1" gutterBottom>
                  Safety Audits
                </Typography>
                <List dense>
                  <ListItem>
                    <ListItemIcon><SettingsIcon fontSize="small" /></ListItemIcon>
                    <ListItemText primary="Audit ID → audit_id" />
                  </ListItem>
                  <ListItem>
                    <ListItemIcon><SettingsIcon fontSize="small" /></ListItemIcon>
                    <ListItemText primary="Audit Date → audit_date" />
                  </ListItem>
                  <ListItem>
                    <ListItemIcon><SettingsIcon fontSize="small" /></ListItemIcon>
                    <ListItemText primary="Compliance Score → compliance_score" />
                  </ListItem>
                  <ListItem>
                    <ListItemIcon><SettingsIcon fontSize="small" /></ListItemIcon>
                    <ListItemText primary="Findings → findings" />
                  </ListItem>
                </List>
              </Grid>
            </Grid>
          </Box>
        )}
      </Paper>

      {/* Sheet Details Dialog */}
      <Dialog
        open={sheetDetailsOpen}
        onClose={() => setSheetDetailsOpen(false)}
        maxWidth="md"
        fullWidth
      >
        <DialogTitle>
          Sheet Details: {selectedSheet?.name}
        </DialogTitle>
        <DialogContent>
          {selectedSheet && (
            <Box>
              <Grid container spacing={2} mb={3}>
                <Grid item xs={6}>
                  <Typography variant="body2" color="textSecondary">Sheet ID</Typography>
                  <Typography variant="body1">{selectedSheet.id}</Typography>
                </Grid>
                <Grid item xs={6}>
                  <Typography variant="body2" color="textSecondary">Access Level</Typography>
                  <Chip label={selectedSheet.access_level} size="small" />
                </Grid>
                <Grid item xs={6}>
                  <Typography variant="body2" color="textSecondary">Rows</Typography>
                  <Typography variant="body1">{selectedSheet.row_count}</Typography>
                </Grid>
                <Grid item xs={6}>
                  <Typography variant="body2" color="textSecondary">Columns</Typography>
                  <Typography variant="body1">{selectedSheet.column_count}</Typography>
                </Grid>
              </Grid>

              {selectedSheet.columns && (
                <Box>
                  <Typography variant="subtitle1" gutterBottom>Columns</Typography>
                  <TableContainer>
                    <Table size="small">
                      <TableHead>
                        <TableRow>
                          <TableCell>Title</TableCell>
                          <TableCell>Type</TableCell>
                          <TableCell>Primary</TableCell>
                          <TableCell>Index</TableCell>
                        </TableRow>
                      </TableHead>
                      <TableBody>
                        {selectedSheet.columns.map((column) => (
                          <TableRow key={column.id}>
                            <TableCell>{column.title}</TableCell>
                            <TableCell>{column.type}</TableCell>
                            <TableCell>{column.primary ? 'Yes' : 'No'}</TableCell>
                            <TableCell>{column.index}</TableCell>
                          </TableRow>
                        ))}
                      </TableBody>
                    </Table>
                  </TableContainer>
                </Box>
              )}
            </Box>
          )}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setSheetDetailsOpen(false)}>Close</Button>
        </DialogActions>
      </Dialog>
    </Box>
  )
}

export default DataSources