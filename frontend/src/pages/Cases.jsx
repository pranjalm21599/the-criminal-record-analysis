import React, { useState, useEffect } from 'react'
import { Plus, Search, Eye, Edit, Trash2, FileText, Users, Phone, CreditCard, Calendar, ChevronDown, ChevronUp, Loader2 } from 'lucide-react'
import { useApp } from '../context/AppContext'
import { format } from 'date-fns'

export default function Cases() {
  const { cases, selectedCase, setSelectedCase, createCase, loading, error, loadCases } = useApp()
  const [showCreateModal, setShowCreateModal] = useState(false)
  const [newCase, setNewCase] = useState({ title: '', description: '' })
  const [searchQuery, setSearchQuery] = useState('')
  const [expandedCase, setExpandedCase] = useState(null)
  const [creating, setCreating] = useState(false)
  
  const handleCreate = async (e) => {
    e.preventDefault()
    if (!newCase.title.trim()) return
    
    setCreating(true)
    try {
      await createCase(newCase)
      setShowCreateModal(false)
      setNewCase({ title: '', description: '' })
    } finally {
      setCreating(false)
    }
  }
  
  const filteredCases = cases.filter(c => 
    c.case_number.toLowerCase().includes(searchQuery.toLowerCase()) ||
    c.title.toLowerCase().includes(searchQuery.toLowerCase())
  )
  
  return (
    <div>
      <div className="page-header" style={{display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '1rem'}}>
        <div>
          <h1 className="page-title">Cases</h1>
          <p className="page-subtitle">Manage investigation cases and view evidence summary</p>
        </div>
        <button className="btn btn-primary" onClick={() => setShowCreateModal(true)}>
          <Plus size={18} /> New Case
        </button>
      </div>
      
      {error && (
        <div style={{background: '#fee2e2', color: '#991b1b', padding: '1rem', borderRadius: 'var(--radius)', marginBottom: '1.5rem', display: 'flex', justifyContent: 'space-between', alignItems: 'center'}}>
          <span>{error}</span>
          <button onClick={() => setError(null)} style={{color: 'inherit'}}>✕</button>
        </div>
      )}
      
      {/* Search */}
      <div style={{marginBottom: '1.5rem'}}>
        <div style={{position: 'relative', maxWidth: '400px'}}>
          <Search size={18} style={{position: 'absolute', left: '12px', top: '50%', transform: 'translateY(-50%)', color: 'var(--text-muted)'}} />
          <input
            type="text"
            className="search-input"
            placeholder="Search cases..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            style={{paddingLeft: '40px'}}
          />
        </div>
      </div>
      
      {/* Cases Table */}
      <div className="card">
        <div className="table-container">
          <table className="table">
            <thead>
              <tr>
                <th>Case Number</th>
                <th>Title</th>
                <th>Status</th>
                <th>FIRs</th>
                <th>Calls</th>
                <th>Transactions</th>
                <th>Entities</th>
                <th>Created</th>
                <th style={{width: '80px'}}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {filteredCases.length === 0 ? (
                <tr>
                  <td colSpan={9} style={{textAlign: 'center', padding: '3rem', color: 'var(--text-muted)'}}>
                    <FileText className="empty-state-icon" size={48} style={{margin: '0 auto 1rem'}} />
                    <div>No cases found</div>
                    {searchQuery && <button className="btn btn-secondary btn-sm" style={{marginTop: '0.5rem'}} onClick={() => setSearchQuery('')}>Clear search</button>}
                  </td>
                </tr>
              ) : (
                filteredCases.map(caseItem => (
                  <tr key={caseItem.id}>
                    <td style={{fontFamily: 'monospace', fontWeight: 600}}>{caseItem.case_number}</td>
                    <td>{caseItem.title}</td>
                    <td>
                      <span className={`badge ${caseItem.status === 'open' ? 'badge-primary' : caseItem.status === 'closed' ? 'badge-secondary' : 'badge-warning'}`}>
                        {caseItem.status?.replace(/_/g, ' ')}
                      </span>
                    </td>
                    <td>{caseItem.fir_count}</td>
                    <td>{caseItem.call_record_count}</td>
                    <td>{caseItem.transaction_count}</td>
                    <td>{caseItem.entity_count}</td>
                    <td>{format(new Date(caseItem.created_at), 'MMM d, yyyy')}</td>
                    <td>
                      <div style={{display: 'flex', gap: '0.25rem'}}>
                        <button 
                          className="btn btn-secondary btn-sm" 
                          onClick={() => setSelectedCase(caseItem)}
                          title="View details"
                        >
                          <Eye size={16} />
                        </button>
                        <button className="btn btn-secondary btn-sm" title="Edit">
                          <Edit size={16} />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
      
      {/* Case Detail Panel */}
      {selectedCase && (
        <div className="card" style={{marginTop: '1.5rem'}}>
          <div className="card-header" style={{display: 'flex', justifyContent: 'space-between', alignItems: 'center'}}>
            <div>
              <div className="card-title">{selectedCase.title}</div>
              <div style={{fontSize: '0.875rem', color: 'var(--text-secondary)'}}>Case #{selectedCase.case_number}</div>
            </div>
            <button className="btn btn-secondary btn-sm" onClick={() => setSelectedCase(null)}>
              <ChevronUp size={16} /> Close
            </button>
          </div>
          <div className="card-content">
            <div style={{display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '1.5rem', marginBottom: '1.5rem'}}>
              <StatCard label="FIRs" value={selectedCase.fir_count} icon={FileText} color="primary" />
              <StatCard label="Call Records" value={selectedCase.call_record_count} icon={Phone} color="secondary" />
              <StatCard label="Transactions" value={selectedCase.transaction_count} icon={CreditCard} color="warning" />
              <StatCard label="Entities" value={selectedCase.entity_count} icon={Users} color="primary" />
            </div>
            
            {selectedCase.description && (
              <div style={{padding: '1rem', background: 'var(--surface-hover)', borderRadius: 'var(--radius)'}}>
                <strong>Description:</strong>
                <p style={{marginTop: '0.5rem', color: 'var(--text-secondary)'}}>{selectedCase.description}</p>
              </div>
            )}
          </div>
        </div>
      )}
      
      {/* Create Case Modal */}
      {showCreateModal && (
        <div className="modal-overlay" onClick={() => setShowCreateModal(false)} style={{
          position: 'fixed', top: 0, left: 0, right: 0, bottom: 0,
          background: 'rgba(0,0,0,0.5)', display: 'flex', alignItems: 'center',
          justifyContent: 'center', zIndex: 1000, padding: '1rem'
        }}>
          <div className="card" style={{width: '100%', maxWidth: '500px'}} onClick={e => e.stopPropagation()}>
            <div className="card-header">
              <div className="card-title">Create New Case</div>
            </div>
            <form onSubmit={handleCreate}>
              <div className="card-content" style={{display: 'flex', flexDirection: 'column', gap: '1rem'}}>
                <div>
                  <label style={{display: 'block', fontWeight: 500, marginBottom: '0.5rem'}}>Case Title *</label>
                  <input
                    type="text"
                    className="search-input"
                    value={newCase.title}
                    onChange={(e) => setNewCase(prev => ({...prev, title: e.target.value}))}
                    placeholder="Enter case title"
                    required
                  />
                </div>
                <div>
                  <label style={{display: 'block', fontWeight: 500, marginBottom: '0.5rem'}}>Description</label>
                  <textarea
                    className="search-input"
                    value={newCase.description}
                    onChange={(e) => setNewCase(prev => ({...prev, description: e.target.value}))}
                    placeholder="Optional description"
                    rows={3}
                    style={{resize: 'vertical'}}
                  />
                </div>
                <div style={{display: 'flex', gap: '0.5rem', justifyContent: 'flex-end', marginTop: '0.5rem'}}>
                  <button type="button" className="btn btn-secondary" onClick={() => setShowCreateModal(false)}>Cancel</button>
                  <button type="submit" className="btn btn-primary" disabled={creating}>
                    {creating ? <Loader2 size={16} style={{animation: 'spin 1s linear infinite'}} /> : 'Create Case'}
                  </button>
                </div>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}

function StatCard({ label, value, icon: Icon, color }) {
  return (
    <div style={{textAlign: 'center', padding: '1rem', background: 'var(--surface-hover)', borderRadius: 'var(--radius)'}}>
      <div className={`stat-icon ${color}`} style={{margin: '0 auto 0.5rem', width: '40px', height: '40px', fontSize: '1.25rem'}}>
        <Icon size={20} />
      </div>
      <div className="stat-value" style={{fontSize: '1.5rem'}}>{value}</div>
      <div className="stat-label">{label}</div>
    </div>
  )
}