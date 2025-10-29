import React, { useState, useEffect, useRef } from 'react'
import {
  Box,
  Paper,
  TextField,
  Button,
  Typography,
  Card,
  CardContent,
  Chip,
  CircularProgress,
  Alert,
  Tabs,
  Tab,
  Grid,
  List,
  ListItem,
  ListItemText,
  Divider,
  IconButton,
  Tooltip,
  Collapse,
} from '@mui/material'
import {
  Send as SendIcon,
  Psychology as AIIcon,
  Analytics as AnalyticsIcon,
  History as HistoryIcon,
  ExpandMore as ExpandIcon,
  ExpandLess as CollapseIcon,
  ContentCopy as CopyIcon,
  ThumbUp as ThumbUpIcon,
  ThumbDown as ThumbDownIcon,
} from '@mui/icons-material'
import ReactMarkdown from 'react-markdown'

import { queryApi } from '../services/api'
import { QueryResult, QueryIntent } from '../types'

interface QueryHistoryItem extends QueryResult {
  timestamp: Date
  feedback?: 'positive' | 'negative'
}

interface TabPanelProps {
  children?: React.ReactNode
  index: number
  value: number
}

const TabPanel: React.FC<TabPanelProps> = ({ children, value, index }) => {
  return (
    <div hidden={value !== index}>
      {value === index && <Box sx={{ p: 3 }}>{children}</Box>}
    </div>
  )
}

const QueryInterface: React.FC = () => {
  const [query, setQuery] = useState('')
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState<QueryResult | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [tabValue, setTabValue] = useState(0)
  const [queryHistory, setQueryHistory] = useState<QueryHistoryItem[]>([])
  const [examples, setExamples] = useState<any>(null)
  const [intentAnalysis, setIntentAnalysis] = useState<QueryIntent | null>(null)
  const [showDetails, setShowDetails] = useState(false)
  
  const queryInputRef = useRef<HTMLInputElement>(null)

  useEffect(() => {
    // Load query examples on component mount
    loadExamples()
    // Focus on query input
    if (queryInputRef.current) {
      queryInputRef.current.focus()
    }
  }, [])

  const loadExamples = async () => {
    try {
      const examplesData = await queryApi.getExamples()
      setExamples(examplesData)
    } catch (err) {
      console.error('Failed to load examples:', err)
    }
  }

  const handleQuerySubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!query.trim()) return

    setLoading(true)
    setError(null)
    setResult(null)
    setIntentAnalysis(null)

    try {
      // Get intent analysis first
      const intent = await queryApi.analyzeIntent(query)
      setIntentAnalysis(intent.intent_analysis)

      // Process the query
      const queryResult = await queryApi.processQuery(query)
      setResult(queryResult)

      // Add to history
      const historyItem: QueryHistoryItem = {
        ...queryResult,
        timestamp: new Date(),
      }
      setQueryHistory(prev => [historyItem, ...prev.slice(0, 9)]) // Keep last 10
      
      // Switch to results tab
      setTabValue(0)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to process query')
    } finally {
      setLoading(false)
    }
  }

  const handleExampleClick = (exampleQuery: string) => {
    setQuery(exampleQuery)
    if (queryInputRef.current) {
      queryInputRef.current.focus()
    }
  }

  const handleHistoryClick = (historyItem: QueryHistoryItem) => {
    setQuery(historyItem.query)
    setResult(historyItem)
    setIntentAnalysis(historyItem.metadata?.intent_analysis || null)
    setTabValue(0)
  }

  const handleFeedback = (feedback: 'positive' | 'negative') => {
    if (result) {
      setQueryHistory(prev =>
        prev.map(item =>
          item.query === result.query && item.timestamp
            ? { ...item, feedback }
            : item
        )
      )
    }
  }

  const copyToClipboard = (text: string) => {
    navigator.clipboard.writeText(text)
  }

  const getEngineIcon = (engine: string) => {
    switch (engine) {
      case 'rag':
        return <AIIcon color="primary" />
      case 'analytics':
        return <AnalyticsIcon color="secondary" />
      case 'hybrid':
        return <Box display="flex"><AIIcon color="primary" /><AnalyticsIcon color="secondary" /></Box>
      default:
        return <AIIcon />
    }
  }

  const getEngineColor = (queryType: string) => {
    switch (queryType) {
      case 'conversational':
        return 'primary'
      case 'analytical':
        return 'secondary'
      case 'hybrid':
        return 'warning'
      default:
        return 'default'
    }
  }

  return (
    <Box>
      <Typography variant="h4" component="h1" gutterBottom>
        Query Interface
      </Typography>
      <Typography variant="body1" color="textSecondary" paragraph>
        Ask questions about safety data or request analytical insights. The system will automatically 
        route your query to the appropriate engine.
      </Typography>

      {/* Query Input */}
      <Paper sx={{ p: 3, mb: 3 }}>
        <Box component="form" onSubmit={handleQuerySubmit}>
          <TextField
            ref={queryInputRef}
            fullWidth
            multiline
            rows={3}
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Ask a question about safety data... 
Examples: 'What were the main incidents last month?' or 'Calculate average resolution time by department'"
            variant="outlined"
            disabled={loading}
            sx={{ mb: 2 }}
          />
          <Box display="flex" justifyContent="space-between" alignItems="center">
            <Box>
              {intentAnalysis && (
                <Chip
                  icon={getEngineIcon(intentAnalysis.suggested_engine)}
                  label={`${intentAnalysis.query_type} (${(intentAnalysis.confidence * 100).toFixed(0)}%)`}
                  color={getEngineColor(intentAnalysis.query_type) as any}
                  size="small"
                  sx={{ mr: 1 }}
                />
              )}
            </Box>
            <Button
              type="submit"
              variant="contained"
              disabled={!query.trim() || loading}
              startIcon={loading ? <CircularProgress size={20} /> : <SendIcon />}
            >
              {loading ? 'Processing...' : 'Send Query'}
            </Button>
          </Box>
        </Box>
      </Paper>

      {/* Error Display */}
      {error && (
        <Alert severity="error" sx={{ mb: 3 }} onClose={() => setError(null)}>
          {error}
        </Alert>
      )}

      {/* Results and Examples Tabs */}
      <Paper>
        <Tabs value={tabValue} onChange={(_, newValue) => setTabValue(newValue)}>
          <Tab label="Results" />
          <Tab label="Examples" />
          <Tab label="History" />
        </Tabs>

        {/* Results Tab */}
        <TabPanel value={tabValue} index={0}>
          {result ? (
            <Box>
              {/* Query Info */}
              <Card sx={{ mb: 2 }}>
                <CardContent>
                  <Box display="flex" justifyContent="space-between" alignItems="flex-start" mb={2}>
                    <Box>
                      <Typography variant="h6" gutterBottom>
                        Query: "{result.query}"
                      </Typography>
                      <Box display="flex" gap={1} mb={1}>
                        <Chip
                          icon={getEngineIcon(result.engine_used)}
                          label={result.query_type}
                          color={getEngineColor(result.query_type) as any}
                          size="small"
                        />
                        <Chip
                          label={`${(result.confidence * 100).toFixed(0)}% confidence`}
                          size="small"
                          variant="outlined"
                        />
                        <Chip
                          label={`${result.processing_time.toFixed(2)}s`}
                          size="small"
                          variant="outlined"
                        />
                      </Box>
                    </Box>
                    <Box>
                      <Tooltip title="Copy response">
                        <IconButton onClick={() => copyToClipboard(JSON.stringify(result.result, null, 2))}>
                          <CopyIcon />
                        </IconButton>
                      </Tooltip>
                    </Box>
                  </Box>

                  {/* Feedback Buttons */}
                  <Box display="flex" gap={1} mb={2}>
                    <Button
                      size="small"
                      startIcon={<ThumbUpIcon />}
                      onClick={() => handleFeedback('positive')}
                      variant="outlined"
                      color="success"
                    >
                      Helpful
                    </Button>
                    <Button
                      size="small"
                      startIcon={<ThumbDownIcon />}
                      onClick={() => handleFeedback('negative')}
                      variant="outlined"
                      color="error"
                    >
                      Not Helpful
                    </Button>
                  </Box>

                  {/* Toggle Details */}
                  <Button
                    size="small"
                    onClick={() => setShowDetails(!showDetails)}
                    startIcon={showDetails ? <CollapseIcon /> : <ExpandIcon />}
                  >
                    {showDetails ? 'Hide' : 'Show'} Details
                  </Button>
                </CardContent>
              </Card>

              {/* Response Content */}
              <Card sx={{ mb: 2 }}>
                <CardContent>
                  <Typography variant="h6" gutterBottom>
                    Response
                  </Typography>
                  {typeof result.result === 'string' ? (
                    <ReactMarkdown>{result.result}</ReactMarkdown>
                  ) : result.result?.response ? (
                    <ReactMarkdown>{result.result.response}</ReactMarkdown>
                  ) : (
                    <Box component="pre" sx={{ whiteSpace: 'pre-wrap', fontFamily: 'monospace' }}>
                      {JSON.stringify(result.result, null, 2)}
                    </Box>
                  )}
                </CardContent>
              </Card>

              {/* Detailed Analysis */}
              <Collapse in={showDetails}>
                <Card>
                  <CardContent>
                    <Typography variant="h6" gutterBottom>
                      Analysis Details
                    </Typography>
                    <Grid container spacing={2}>
                      <Grid item xs={12} md={6}>
                        <Typography variant="subtitle2" gutterBottom>
                          Intent Analysis
                        </Typography>
                        <Box component="pre" sx={{ fontSize: '0.8rem', whiteSpace: 'pre-wrap' }}>
                          {JSON.stringify(result.metadata?.intent_analysis, null, 2)}
                        </Box>
                      </Grid>
                      <Grid item xs={12} md={6}>
                        <Typography variant="subtitle2" gutterBottom>
                          Processing Metadata
                        </Typography>
                        <Box component="pre" sx={{ fontSize: '0.8rem', whiteSpace: 'pre-wrap' }}>
                          {JSON.stringify({
                            engine_used: result.engine_used,
                            processing_time: result.processing_time,
                            confidence: result.confidence,
                          }, null, 2)}
                        </Box>
                      </Grid>
                    </Grid>
                  </CardContent>
                </Card>
              </Collapse>
            </Box>
          ) : (
            <Box textAlign="center" py={4}>
              <Typography variant="body1" color="textSecondary">
                Submit a query to see results here
              </Typography>
            </Box>
          )}
        </TabPanel>

        {/* Examples Tab */}
        <TabPanel value={tabValue} index={1}>
          {examples ? (
            <Grid container spacing={3}>
              <Grid item xs={12} md={4}>
                <Typography variant="h6" gutterBottom color="primary">
                  Conversational Queries
                </Typography>
                <List>
                  {examples.conversational_queries?.map((example: string, index: number) => (
                    <ListItem
                      key={index}
                      button
                      onClick={() => handleExampleClick(example)}
                      sx={{ border: 1, borderColor: 'divider', borderRadius: 1, mb: 1 }}
                    >
                      <ListItemText primary={example} />
                    </ListItem>
                  ))}
                </List>
              </Grid>
              
              <Grid item xs={12} md={4}>
                <Typography variant="h6" gutterBottom color="secondary">
                  Analytical Queries
                </Typography>
                <List>
                  {examples.analytical_queries?.map((example: string, index: number) => (
                    <ListItem
                      key={index}
                      button
                      onClick={() => handleExampleClick(example)}
                      sx={{ border: 1, borderColor: 'divider', borderRadius: 1, mb: 1 }}
                    >
                      <ListItemText primary={example} />
                    </ListItem>
                  ))}
                </List>
              </Grid>
              
              <Grid item xs={12} md={4}>
                <Typography variant="h6" gutterBottom color="warning.main">
                  Hybrid Queries
                </Typography>
                <List>
                  {examples.hybrid_queries?.map((example: string, index: number) => (
                    <ListItem
                      key={index}
                      button
                      onClick={() => handleExampleClick(example)}
                      sx={{ border: 1, borderColor: 'divider', borderRadius: 1, mb: 1 }}
                    >
                      <ListItemText primary={example} />
                    </ListItem>
                  ))}
                </List>
              </Grid>
            </Grid>
          ) : (
            <CircularProgress />
          )}
        </TabPanel>

        {/* History Tab */}
        <TabPanel value={tabValue} index={2}>
          {queryHistory.length > 0 ? (
            <List>
              {queryHistory.map((item, index) => (
                <React.Fragment key={index}>
                  <ListItem
                    button
                    onClick={() => handleHistoryClick(item)}
                    sx={{ border: 1, borderColor: 'divider', borderRadius: 1, mb: 1 }}
                  >
                    <ListItemText
                      primary={
                        <Box display="flex" alignItems="center" gap={1}>
                          {getEngineIcon(item.engine_used)}
                          <Typography variant="body1">{item.query}</Typography>
                        </Box>
                      }
                      secondary={
                        <Box display="flex" justifyContent="space-between" alignItems="center" mt={1}>
                          <Typography variant="caption">
                            {item.timestamp.toLocaleString()}
                          </Typography>
                          <Box display="flex" gap={1}>
                            <Chip
                              label={item.query_type}
                              size="small"
                              color={getEngineColor(item.query_type) as any}
                            />
                            {item.feedback && (
                              <Chip
                                icon={item.feedback === 'positive' ? <ThumbUpIcon /> : <ThumbDownIcon />}
                                label={item.feedback}
                                size="small"
                                color={item.feedback === 'positive' ? 'success' : 'error'}
                              />
                            )}
                          </Box>
                        </Box>
                      }
                    />
                  </ListItem>
                  {index < queryHistory.length - 1 && <Divider />}
                </React.Fragment>
              ))}
            </List>
          ) : (
            <Box textAlign="center" py={4}>
              <HistoryIcon sx={{ fontSize: 48, color: 'text.secondary', mb: 2 }} />
              <Typography variant="body1" color="textSecondary">
                No query history yet. Submit your first query to see it here.
              </Typography>
            </Box>
          )}
        </TabPanel>
      </Paper>
    </Box>
  )
}

export default QueryInterface