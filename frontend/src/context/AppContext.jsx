import React, { createContext, useContext, useState, useCallback, useEffect } from 'react'
import { casesApi, uploadApi, recordsApi, graphApiService, analysisApiService, aiApiService } from '../services/api'

const AppContext = createContext(null)

export function AppProvider({ children }) {
  const [cases, setCases] = useState([])
  const [selectedCase, setSelectedCase] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [graphStats, setGraphStats] = useState(null)
  const [riskScores, setRiskScores] = useState([])
  const [communities, setCommunities] = useState([])
  const [centrality, setCentrality] = useState({})
  const [transactionAnomalies, setTransactionAnomalies] = useState([])
  const [callAnomalies, setCallAnomalies] = useState([])
  
  // Load cases on mount
  useEffect(() => {
    loadCases()
    loadGraphStats()
    loadAnalysisData()
  }, [])
  
  const loadCases = useCallback(async () => {
    try {
      const response = await casesApi.list()
      setCases(response.data)
    } catch (err) {
      console.error('Failed to load cases:', err)
    }
  }, [])
  
  const loadGraphStats = useCallback(async () => {
    try {
      const response = await graphApiService.getStats()
      setGraphStats(response.data)
    } catch (err) {
      console.error('Failed to load graph stats:', err)
    }
  }, [])
  
  const loadAnalysisData = useCallback(async () => {
    try {
      const [riskRes, commRes, centRes, txnRes, callRes] = await Promise.allSettled([
        analysisApiService.getAllRiskScores(),
        analysisApiService.getCommunities(),
        analysisApiService.getCentrality(),
        analysisApiService.getTransactionAnomalies(),
        analysisApiService.getCallAnomalies(),
      ])
      
      if (riskRes.status === 'fulfilled') setRiskScores(riskRes.value.data.risk_scores || [])
      if (commRes.status === 'fulfilled') setCommunities(commRes.value.data.communities || [])
      if (centRes.status === 'fulfilled') setCentrality(centRes.value.data)
      if (txnRes.status === 'fulfilled') setTransactionAnomalies(txnRes.value.data.anomalies || [])
      if (callRes.status === 'fulfilled') setCallAnomalies(callRes.value.data.anomalies || [])
    } catch (err) {
      console.error('Failed to load analysis data:', err)
    }
  }, [])
  
  const createCase = useCallback(async (data) => {
    setLoading(true)
    setError(null)
    try {
      const response = await casesApi.create(data)
      setCases(prev => [response.data, ...prev])
      return response.data
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to create case')
      throw err
    } finally {
      setLoading(false)
    }
  }, [])
  
  const uploadFir = useCallback(async (caseId, file) => {
    setLoading(true)
    setError(null)
    try {
      const response = await uploadApi.uploadFir(caseId, file)
      // Refresh data after upload
      await Promise.all([loadCases(), loadGraphStats(), loadAnalysisData()])
      return response.data
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to upload FIR')
      throw err
    } finally {
      setLoading(false)
    }
  }, [loadCases, loadGraphStats, loadAnalysisData])
  
  const uploadCdr = useCallback(async (caseId, file) => {
    setLoading(true)
    setError(null)
    try {
      const response = await uploadApi.uploadCdr(caseId, file)
      await loadCases()
      return response.data
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to upload CDR')
      throw err
    } finally {
      setLoading(false)
    }
  }, [loadCases])
  
  const uploadTransactions = useCallback(async (caseId, file) => {
    setLoading(true)
    setError(null)
    try {
      const response = await uploadApi.uploadTransactions(caseId, file)
      await Promise.all([loadCases(), loadAnalysisData()])
      return response.data
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to upload transactions')
      throw err
    } finally {
      setLoading(false)
    }
  }, [loadCases, loadAnalysisData])
  
  const searchEntities = useCallback(async (query, caseId) => {
    try {
      const response = await recordsApi.searchEntities({ q: query, case_id: caseId })
      return response.data
    } catch (err) {
      console.error('Search failed:', err)
      return { entities: [], total: 0 }
    }
  }, [])
  
  const getPersonNetwork = useCallback(async (name, depth = 2) => {
    try {
      const response = await graphApiService.getPersonNetwork(name, depth)
      return response.data
    } catch (err) {
      console.error('Failed to get person network:', err)
      return { nodes: [], edges: [] }
    }
  }, [])
  
  const getShortestPath = useCallback(async (person1, person2) => {
    try {
      const response = await graphApiService.getShortestPath(person1, person2)
      return response.data
    } catch (err) {
      console.error('Failed to get shortest path:', err)
      return { path: [], found: false }
    }
  }, [])
  
  const getFullGraph = useCallback(async (limit = 500) => {
    try {
      const response = await graphApiService.getFullGraph(limit)
      return response.data
    } catch (err) {
      console.error('Failed to get full graph:', err)
      return { nodes: [], edges: [] }
    }
  }, [])
  
  const askAI = useCallback(async (question, conversationId) => {
    try {
      const response = await aiApiService.ask(question, conversationId)
      return response.data
    } catch (err) {
      console.error('AI query failed:', err)
      return { answer: 'Error querying AI service', sources: [], conversation_id: conversationId }
    }
  }, [])
  
  const chatAI = useCallback(async (message, conversationId) => {
    try {
      const response = await aiApiService.chat(message, conversationId)
      return response.data
    } catch (err) {
      console.error('AI chat failed:', err)
      return { response: 'Error in chat', conversation_id: conversationId }
    }
  }, [])
  
  const runFullAnalysis = useCallback(async () => {
    setLoading(true)
    try {
      const response = await analysisApiService.runFullAnalysis()
      await loadAnalysisData()
      return response.data
    } catch (err) {
      console.error('Full analysis failed:', err)
      throw err
    } finally {
      setLoading(false)
    }
  }, [loadAnalysisData])
  
  const refreshAllData = useCallback(async () => {
    await Promise.all([loadCases(), loadGraphStats(), loadAnalysisData()])
  }, [loadCases, loadGraphStats, loadAnalysisData])
  
  const value = {
    // State
    cases,
    selectedCase,
    loading,
    error,
    graphStats,
    riskScores,
    communities,
    centrality,
    transactionAnomalies,
    callAnomalies,
    
    // Actions
    setSelectedCase,
    setError,
    createCase,
    uploadFir,
    uploadCdr,
    uploadTransactions,
    searchEntities,
    getPersonNetwork,
    getShortestPath,
    getFullGraph,
    askAI,
    chatAI,
    runFullAnalysis,
    refreshAllData,
    loadCases,
    loadGraphStats,
    loadAnalysisData,
  }
  
  return (
    <AppContext.Provider value={value}>
      {children}
    </AppContext.Provider>
  )
}

export function useApp() {
  const context = useContext(AppContext)
  if (!context) {
    throw new Error('useApp must be used within an AppProvider')
  }
  return context
}