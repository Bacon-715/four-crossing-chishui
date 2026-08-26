import axios from 'axios'

const apiClient = axios.create({
  baseURL: '/api',
  timeout: 120000,
  headers: {
    'Content-Type': 'application/json'
  }
})

apiClient.interceptors.request.use(
  config => {
    return config
  },
  error => {
    console.error('请求错误:', error)
    return Promise.reject(error)
  }
)

apiClient.interceptors.response.use(
  response => {
    return response.data
  },
  error => {
    const message = error.response?.data?.message || error.message || '请求失败'
    console.error('API错误:', message)
    return Promise.reject(error)
  }
)

export default apiClient

export const knowledgeApi = {
  getGraphData() {
    return apiClient.get('/knowledge/graph')
  },

  getQuintuples() {
    return apiClient.get('/knowledge/quintuples')
  },

  getStatistics() {
    return apiClient.get('/knowledge/statistics')
  },

  search(query) {
    return apiClient.post(`/knowledge/entity/search?query=${encodeURIComponent(query)}`)
  },

  getEntity(id) {
    return apiClient.get(`/knowledge/entity/${id}`)
  },

  getRelations(entityId) {
    return apiClient.get(`/knowledge/entity/${entityId}/relations`)
  }
}

export const chatApi = {
  ask(question) {
    return apiClient.post('/chat/ask', { question })
  },

  getHistory() {
    return apiClient.get('/chat/history')
  },

  clearHistory() {
    return apiClient.delete('/chat/history')
  }
}

export const evidenceApi = {
  listArchives(params = {}) {
    return apiClient.get('/evidence/archives', { params })
  },

  getEvidence(entityId) {
    return apiClient.get(`/evidence/${entityId}`)
  },

  searchEvidence(params) {
    return apiClient.post('/evidence/search', params)
  },

  getDocument(docId) {
    return apiClient.get(`/evidence/archive/${docId}`)
  }
}

export const simulationApi = {
  simulate(params) {
    return apiClient.post('/simulation/ask', params)
  },

  ask(params) {
    return apiClient.post('/simulation/ask', params)
  },

  getAlternatives(eventId) {
    return apiClient.get(`/simulation/alternatives/${eventId}`)
  },

  listSimulations() {
    return apiClient.get('/simulation/')
  }
}
