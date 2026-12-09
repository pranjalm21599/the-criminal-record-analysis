import React, { useState, useEffect, useRef, useCallback } from 'react'
import { Send, BotMessageSquare, User, Loader2, RotateCcw, Copy, Check, AlertCircle, Lightbulb, X } from 'lucide-react'
import { useApp } from '../context/AppContext'
import { format } from 'date-fns'

const SAMPLE_QUESTIONS = [
  "Who are the top suspects in this network?",
  "How is Ravi Kumar connected to Imran Sheikh?",
  "What suspicious financial patterns exist?",
  "Show me the criminal groups detected.",
  "Which transactions look like money laundering?",
  "Who are the key connectors in the network?",
  "Summarize the current investigation.",
  "What call patterns are suspicious?"
]

export default function Chat() {
  const { askAI, chatAI, loading, error } = useApp()
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [conversationId, setConversationId] = useState(null)
  const [sending, setSending] = useState(false)
  const [showSamples, setShowSamples] = useState(true)
  const [copiedMessageId, setCopiedMessageId] = useState(null)
  const messagesEndRef = useRef(null)
  const inputRef = useRef(null)
  
  const scrollToBottom = useCallback(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [])
  
  useEffect(() => {
    scrollToBottom()
  }, [messages, scrollToBottom])
  
  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!input.trim() || sending) return
    
    const userMessage = input.trim()
    setInput('')
    setShowSamples(false)
    setSending(true)
    
    // Add user message immediately
    const tempId = `temp-${Date.now()}`
    setMessages(prev => [...prev, {
      id: tempId,
      role: 'user',
      content: userMessage,
      timestamp: new Date()
    }])
    
    try {
      const result = await chatAI(userMessage, conversationId)
      
      if (result.conversation_id && !conversationId) {
        setConversationId(result.conversation_id)
      }
      
      // Replace temp message with actual response
      setMessages(prev => [
        ...prev.filter(m => m.id !== tempId),
        { id: tempId, role: 'user', content: userMessage, timestamp: new Date() },
        { 
          id: `assistant-${Date.now()}`, 
          role: 'assistant', 
          content: result.response || result.answer, 
          timestamp: new Date(),
          sources: result.sources,
          intent: result.intent
        }
      ])
    } catch (err) {
      console.error('Chat error:', err)
      setMessages(prev => [
        ...prev.filter(m => m.id !== tempId),
        { id: tempId, role: 'user', content: userMessage, timestamp: new Date() },
        { 
          id: `error-${Date.now()}`, 
          role: 'assistant', 
          content: 'Sorry, I encountered an error. Please try again.', 
          timestamp: new Date(),
          error: true
        }
      ])
    } finally {
      setSending(false)
    }
  }
  
  const handleSampleClick = (question) => {
    setInput(question)
    inputRef.current?.focus()
  }
  
  const handleCopy = (content, messageId) => {
    navigator.clipboard.writeText(content)
    setCopiedMessageId(messageId)
    setTimeout(() => setCopiedMessageId(null), 2000)
  }
  
  const handleNewChat = () => {
    setMessages([])
    setConversationId(null)
    setShowSamples(true)
    setInput('')
  }
  
  const formatSources = (sources) => {
    if (!sources || !sources.length) return null
    const sourceLabels = {
      risk_scores: 'Risk Scores',
      graph_paths: 'Graph Paths',
      transaction_anomalies: 'Transaction Anomalies',
      call_anomalies: 'Call Anomalies',
      communities: 'Communities',
      centrality: 'Centrality',
      semantic_search: 'Semantic Search'
    }
    return sources.map(s => sourceLabels[s] || s).join(', ')
  }
  
  return (
    <div className="chat-container">
      {/* Header with new chat button */}
      <div style={{padding: '1rem 1.5rem', borderBottom: '1px solid var(--border)', display: 'flex', justifyContent: 'space-between', alignItems: 'center'}}>
        <div style={{display: 'flex', alignItems: 'center', gap: '0.5rem'}}>
          <BotMessageSquare size={20} color="var(--secondary)" />
          <span style={{fontWeight: 600}}>AI Investigation Assistant</span>
          {conversationId && (
            <span style={{fontSize: '0.75rem', color: 'var(--text-muted)', fontFamily: 'monospace'}}>
              {conversationId.slice(0, 20)}...
            </span>
          )}
        </div>
        <button className="btn btn-secondary btn-sm" onClick={handleNewChat} title="New conversation">
          <RotateCcw size={16} /> New Chat
        </button>
      </div>
      
      {/* Messages */}
      <div className="chat-messages" role="log" aria-live="polite">
        {messages.length === 0 && showSamples && (
          <div style={{flex: 1, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', padding: '2rem', textAlign: 'center'}}>
            <BotMessageSquare size={64} color="var(--text-muted)" style={{marginBottom: '1rem', opacity: 0.5}} />
            <h3 style={{fontSize: '1.25rem', fontWeight: 600, marginBottom: '0.5rem', color: 'var(--text-primary)'}}>
              How can I help with your investigation?
            </h3>
            <p style={{color: 'var(--text-secondary)', marginBottom: '1.5rem', maxWidth: '400px'}}>
              Ask questions about suspects, connections, financial patterns, or criminal groups. I'll answer using evidence from the knowledge graph.
            </p>
            <div style={{display: 'flex', flexDirection: 'column', gap: '0.5rem', width: '100%', maxWidth: '400px'}}>
              {SAMPLE_QUESTIONS.map((q, i) => (
                <button
                  key={i}
                  onClick={() => handleSampleClick(q)}
                  style={{
                    textAlign: 'left', padding: '0.75rem 1rem', borderRadius: 'var(--radius)',
                    border: '1px solid var(--border)', background: 'var(--surface)',
                    color: 'var(--text-primary)', fontSize: '0.875rem',
                    transition: 'all 0.2s', display: 'flex', alignItems: 'center', gap: '0.5rem'
                  }}
                  onMouseEnter={(e) => { e.target.style.borderColor = 'var(--primary)'; e.target.style.background = '#eff6ff' }}
                  onMouseLeave={(e) => { e.target.style.borderColor = 'var(--border)'; e.target.style.background = 'var(--surface)' }}
                >
                  <Lightbulb size={16} color="var(--warning)" />
                  {q}
                </button>
              ))}
            </div>
          </div>
        )}
        
        {messages.map((message) => (
          <div key={message.id} className={`chat-message ${message.role}`}>
            <div className="message-avatar">
              {message.role === 'user' ? <User size={16} /> : <BotMessageSquare size={16} />}
            </div>
            <div className="message-content">
              <div className="message-text">{message.content}</div>
              {(message.sources || message.intent) && (
                <div className="message-sources">
                  {message.intent && <span>Intent: {message.intent.replace(/_/g, ' ')}</span>}
                  {message.sources && message.sources.length > 0 && (
                    <>
                      {message.intent && ' • '}
                      <span>Sources: {formatSources(message.sources)}</span>
                    </>
                  )}
                  {message.error && <span style={{color: 'var(--accent)'}}>⚠ Error in response</span>}
                </div>
              )}
              <div style={{display: 'flex', gap: '0.5rem', marginTop: '0.5rem'}}>
                <button
                  className="btn btn-secondary btn-sm"
                  onClick={() => handleCopy(message.content, message.id)}
                  style={{padding: '0.25rem 0.5rem', fontSize: '0.75rem'}}
                >
                  {copiedMessageId === message.id ? <Check size={12} /> : <Copy size={12} />}
                  {copiedMessageId === message.id ? ' Copied' : ' Copy'}
                </button>
              </div>
            </div>
          </div>
        ))}
        
        {sending && (
          <div className="chat-message assistant">
            <div className="message-avatar">
              <BotMessageSquare size={16} />
            </div>
            <div className="message-content">
              <div className="message-text" style={{display: 'flex', alignItems: 'center', gap: '0.5rem', color: 'var(--text-muted)'}}>
                <Loader2 size={16} style={{animation: 'spin 1s linear infinite'}} />
                Thinking...
              </div>
            </div>
          </div>
        )}
        
        <div ref={messagesEndRef} />
      </div>
      
      {/* Input */}
      <form className="chat-input-area" onSubmit={handleSubmit}>
        <div className="chat-input-form">
          <input
            ref={inputRef}
            type="text"
            className="chat-input"
            placeholder={messages.length === 0 ? "Ask a question about the investigation..." : "Follow up..."}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            disabled={sending}
            aria-label="Chat input"
          />
          <button
            type="submit"
            className="btn btn-primary"
            disabled={!input.trim() || sending}
            style={{minWidth: '80px'}}
          >
            {sending ? <Loader2 size={16} style={{animation: 'spin 1s linear infinite'}} /> : <Send size={18} />}
          </button>
        </div>
      </form>
    </div>
  )
}