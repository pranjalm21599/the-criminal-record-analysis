import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
})

const graphApi = axios.create({
  baseURL: '/graph',
  timeout: 30000,
})

const analysisApi = axios.create({
  baseURL: '/analysis',
  timeout: 60000,
})

const aiApi = axios.create({
  baseURL: '/chat',
  timeout: 60000,
})

// Request interceptor for error handling
const setupInterceptors = (instance) => {
  instance.interceptors.response.use(
    (response) => response,
    (error) => {
      if (error.code === 'ECONNABORTED') {
        console.error('Request timeout')
      } else if (!error.response) {
        console.error('Network error - service may be unavailable')
      }
      return Promise.reject(error)
    }
  )
}

setupInterceptors(api)
setupInterceptors(graphApi)
setupInterceptors(analysisApi)
setupInterceptors(aiApi)

// Backend API (port 8000)
export const casesApi = {
  list: (params) => api.get('/cases', { params }),
  get: (id) => api.get(`/cases/${id}`),
  getSummary: (id) => api.get(`/cases/${id}/summary`),
  create: (data) => api.post('/cases', data),
  update: (id, data) => api.patch(`/cases/${id}`, data),
  delete: (id) => api.delete(`/cases/${id}`),
}

export const uploadApi = {
  uploadFir: (caseId, file) => {
    const formData = new FormData()
    formData.append('case_id', caseId)
    formData.append('file', file)
    return api.post('/upload/fir', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
  uploadCdr: (caseId, file) => {
    const formData = new FormData()
    formData.append('case_id', caseId)
    formData.append('file', file)
    return api.post('/upload/call-records', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
  uploadTransactions: (caseId, file) => {
    const formData = new FormData()
    formData.append('case_id', caseId)
    formData.append('file', file)
    return api.post('/upload/transactions', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
}

export const recordsApi = {
  getCalls: (params) => api.get('/records/calls', { params }),
  getTransactions: (params) => api.get('/records/transactions', { params }),
  getFirs: (params) => api.get('/records/firs', { params }),
  searchEntities: (params) => api.get('/records/entities', { params }),
  getStats: (params) => api.get('/records/stats', { params }),
}

export const healthApi = {
  check: () => api.get('/health'),
}

// Graph Service API (port 8002)
export const graphApiService = {
  getStats: () => graphApi.get('/graph/stats'),
  search: (q) => graphApi.get('/graph/search', { params: { q } }),
  getPersonNetwork: (name, depth = 2) => graphApi.get(`/graph/person/${encodeURIComponent(name)}/network`, { params: { depth } }),
  getShortestPath: (person1, person2) => graphApi.get('/graph/shortest-path', { params: { person1, person2 } }),
  getFullGraph: (limit = 500) => graphApi.get('/graph/full', { params: { limit } }),
}

// Analysis Service API (port 8003)
export const analysisApiService = {
  getCentrality: () => analysisApi.get('/analysis/centrality'),
  getCommunities: () => analysisApi.get('/analysis/communities'),
  getTransactionAnomalies: () => analysisApi.get('/analysis/anomalies/transactions'),
  getCallAnomalies: () => analysisApi.get('/analysis/anomalies/calls'),
  getAllRiskScores: () => analysisApi.get('/analysis/risk/all'),
  getPersonRisk: (name) => analysisApi.get(`/analysis/risk/${encodeURIComponent(name)}`),
  runFullAnalysis: () => analysisApi.post('/analysis/run-full-analysis'),
}

// AI Service API (port 8004)
export const aiApiService = {
  ask: (question, conversationId) => aiApi.post('/chat/ask', { question, conversation_id: conversationId }),
  chat: (message, conversationId) => aiApi.post('/chat/', { message, conversation_id: conversationId }),
  reset: (conversationId) => aiApi.post('/chat/reset', { conversation_id: conversationId }),
  getSampleQuestions: () => aiApi.get('/chat/sample-questions'),
}

export default api