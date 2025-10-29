import axios from 'axios'

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

// Create axios instance with default config
export const apiClient = axios.create({
  baseURL: `${API_BASE_URL}/api/v1`,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
})

// Request interceptor for adding auth tokens
apiClient.interceptors.request.use(
  (config) => {
    // Add auth token if available
    const token = localStorage.getItem('auth_token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

// Response interceptor for handling errors
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      // Handle unauthorized access
      localStorage.removeItem('auth_token')
      window.location.href = '/login'
    }
    return Promise.reject(error)
  }
)

// Query API
export const queryApi = {
  processQuery: async (query: string, context?: any) => {
    const response = await apiClient.post('/query/process', {
      query,
      context,
      user_id: getCurrentUserId(),
      session_id: getSessionId(),
    })
    return response.data
  },

  analyzeIntent: async (query: string) => {
    const response = await apiClient.get(`/query/intent/${encodeURIComponent(query)}`)
    return response.data
  },

  getExamples: async () => {
    const response = await apiClient.get('/query/examples')
    return response.data
  },

  getHealth: async () => {
    const response = await apiClient.get('/query/health')
    return response.data
  },
}

// Analytics API
export const analyticsApi = {
  executeQuery: async (query: string, parameters?: any, filters?: any, timeRange?: any) => {
    try {
      const response = await apiClient.post('/analytics/query', {
        query,
        parameters: parameters || {},
        filters: filters || {},
        time_range: timeRange,
      })
      return response.data
    } catch (error: any) {
      console.error('Analytics query failed:', error)
      throw new Error(error.response?.data?.detail || 'Failed to execute analytics query')
    }
  },

  calculateMetrics: async (metricType: string, dimensions: string[], filters?: any, aggregation = 'sum') => {
    try {
      const response = await apiClient.post('/analytics/metrics', {
        metric_type: metricType,
        dimensions,
        filters: filters || {},
        aggregation,
      })
      return response.data
    } catch (error: any) {
      console.error('Metrics calculation failed:', error)
      throw new Error(error.response?.data?.detail || 'Failed to calculate metrics')
    }
  },

  getDashboardSummary: async () => {
    try {
      const response = await apiClient.get('/analytics/dashboard/summary')
      return response.data
    } catch (error: any) {
      console.error('Dashboard summary failed:', error)
      throw new Error(error.response?.data?.detail || 'Failed to load dashboard summary')
    }
  },

  getAvailableMetrics: async () => {
    try {
      const response = await apiClient.get('/analytics/available-metrics')
      return response.data
    } catch (error: any) {
      console.error('Available metrics failed:', error)
      throw new Error(error.response?.data?.detail || 'Failed to load available metrics')
    }
  },

  getHealth: async () => {
    try {
      const response = await apiClient.get('/analytics/health')
      return response.data
    } catch (error: any) {
      console.error('Analytics health check failed:', error)
      throw new Error(error.response?.data?.detail || 'Analytics service unavailable')
    }
  },
}

// Smartsheet API
export const smartsheetApi = {
  syncData: async (sheetIds?: string[], forceFullSync = false) => {
    const response = await apiClient.post('/smartsheet/sync', {
      sheet_ids: sheetIds,
      force_full_sync: forceFullSync,
    })
    return response.data
  },

  listSheets: async () => {
    const response = await apiClient.get('/smartsheet/sheets')
    return response.data
  },

  getSheetInfo: async (sheetId: string) => {
    const response = await apiClient.get(`/smartsheet/sheets/${sheetId}/info`)
    return response.data
  },

  getSyncStatus: async () => {
    const response = await apiClient.get('/smartsheet/sync-status')
    return response.data
  },

  getDataMapping: async () => {
    const response = await apiClient.get('/smartsheet/data-mapping')
    return response.data
  },

  getHealth: async () => {
    const response = await apiClient.get('/smartsheet/health')
    return response.data
  },
}

// System API
export const systemApi = {
  getHealth: async () => {
    const response = await apiClient.get('/health')
    return response.data
  },

  getStatus: async () => {
    const response = await apiClient.get('/')
    return response.data
  },
}

// Utility functions
function getCurrentUserId(): string {
  return localStorage.getItem('user_id') || 'anonymous'
}

function getSessionId(): string {
  let sessionId = sessionStorage.getItem('session_id')
  if (!sessionId) {
    sessionId = `session_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`
    sessionStorage.setItem('session_id', sessionId)
  }
  return sessionId
}