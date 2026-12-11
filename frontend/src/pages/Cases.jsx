import React, { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { Plus, Search, Eye, Edit, Trash2, FileText, Users, Phone, CreditCard, Calendar, ChevronDown, ChevronUp, Loader2, Network } from 'lucide-react'
import { useApp } from '../context/AppContext'
import { recordsApi } from '../services/api'
import { format } from 'date-fns'

export default function Cases() {
  const { cases, selectedCase, setSelectedCase, createCase, loading, error, setError, loadCases } = useApp()
  const navigate = useNavigate()
  const [showCreateModal, setShowCreateModal] = useState(false)
  const [newCase, setNewCase] = useState({ title: '', description: '' })
  const [searchQuery, setSearchQuery] = useState('')
  const [expandedCase, setExpandedCase] = useState(null)
  const [creating, setCreating] = useState(false)
  const [activeDetailTab, setActiveDetailTab] = useState('firs')
  const [caseDetails, setCaseDetails] = useState({ firs: [], calls: [], transactions: [], entities: [], loading: false })

  useEffect(() => {
    if (!selectedCase?.id) {
      setCaseDetails({ firs: [], calls: [], transactions: [], entities: [], loading: false })
      return
    }
    let cancelled = false
    const loadCaseDetails = async () => {
      setCaseDetails(prev => ({ ...prev, loading: true }))
      try {
        const [firsRes, callsRes, txnsRes, entsRes] = await Promise.all([
          recordsApi.getFirs({ case_id: selectedCase.id }),
          recordsApi.getCalls({ case_id: selectedCase.id }),
          recordsApi.getTransactions({ case_id: selectedCase.id }),
          recordsApi.searchEntities({ case_id: selectedCase.id, limit: 200 }),
        ])
        if (!cancelled) {
          setCaseDetails({
            firs: firsRes.data || [],
            calls: callsRes.data || [],
            transactions: txnsRes.data || [],
            entities: entsRes.data?.entities || [],
            loading: false,
          })
        }
      } catch (err) {
        console.error('Failed to load case files:', err)
        if (!cancelled) {
          setCaseDetails(prev => ({ ...prev, loading: false }))
        }
      }
    }
    loadCaseDetails()
    return () => { cancelled = true }
  }, [selectedCase?.id])
  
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
                  <tr
                    key={caseItem.id}
                    onClick={() => setSelectedCase(caseItem)}
                    style={{
                      cursor: 'pointer',
                      background: selectedCase?.id === caseItem.id ? 'var(--surface-hover)' : undefined
                    }}
                  >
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
          <div className="card-header" style={{display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.75rem'}}>
            <div>
              <div className="card-title">{selectedCase.title}</div>
              <div style={{fontSize: '0.875rem', color: 'var(--text-secondary)'}}>Case #{selectedCase.case_number}</div>
            </div>
            <div style={{display: 'flex', gap: '0.5rem'}}>
              <button
                className="btn btn-primary btn-sm"
                onClick={() => {
                  const firstPerson = caseDetails.entities.find(e => e.entity_type === 'person')?.value
                  navigate(firstPerson ? `/graph?person=${encodeURIComponent(firstPerson)}` : '/graph')
                }}
              >
                <Network size={16} /> View Network Graph
              </button>
              <button className="btn btn-secondary btn-sm" onClick={() => setSelectedCase(null)}>
                <ChevronUp size={16} /> Close
              </button>
            </div>
          </div>
          <div className="card-content">
            <div style={{display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '1.5rem', marginBottom: '1.5rem'}}>
              <StatCard label="FIRs" value={selectedCase.fir_count} icon={FileText} color="primary" />
              <StatCard label="Call Records" value={selectedCase.call_record_count} icon={Phone} color="secondary" />
              <StatCard label="Transactions" value={selectedCase.transaction_count} icon={CreditCard} color="warning" />
              <StatCard label="Entities" value={selectedCase.entity_count} icon={Users} color="primary" />
            </div>
            
            {selectedCase.description && (
              <div style={{padding: '1rem', background: 'var(--surface-hover)', borderRadius: 'var(--radius)', marginBottom: '1.5rem'}}>
                <strong>Description:</strong>
                <p style={{marginTop: '0.5rem', color: 'var(--text-secondary)'}}>{selectedCase.description}</p>
              </div>
            )}

            {/* Case Files & Records Tabs */}
            <div style={{display: 'flex', gap: '0.5rem', borderBottom: '1px solid var(--border)', marginBottom: '1rem', flexWrap: 'wrap'}}>
              {[
                { id: 'firs', label: `FIR Files (${caseDetails.firs.length})` },
                { id: 'calls', label: `Call Records (${caseDetails.calls.length})` },
                { id: 'transactions', label: `Transactions (${caseDetails.transactions.length})` },
                { id: 'entities', label: `Entities (${caseDetails.entities.length})` },
              ].map(tab => (
                <button
                  key={tab.id}
                  onClick={() => setActiveDetailTab(tab.id)}
                  style={{
                    padding: '0.5rem 1rem',
                    border: 'none',
                    background: 'transparent',
                    cursor: 'pointer',
                    fontWeight: 500,
                    color: activeDetailTab === tab.id ? 'var(--primary)' : 'var(--text-secondary)',
                    borderBottom: activeDetailTab === tab.id ? '2px solid var(--primary)' : '2px solid transparent',
                  }}
                >
                  {tab.label}
                </button>
              ))}
            </div>

            {caseDetails.loading ? (
              <div style={{padding: '1.5rem', textAlign: 'center', color: 'var(--text-muted)'}}>
                Loading case files...
              </div>
            ) : (
              <div>
                {activeDetailTab === 'firs' && (
                  caseDetails.firs.length === 0 ? (
                    <p style={{color: 'var(--text-muted)'}}>No FIR files uploaded for this case yet.</p>
                  ) : (
                    <div style={{display: 'flex', flexDirection: 'column', gap: '1rem'}}>
                      {caseDetails.firs.map(fir => (
                        <div key={fir.id} style={{padding: '1rem', border: '1px solid var(--border)', borderRadius: 'var(--radius)'}}>
                          <div style={{display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.5rem', marginBottom: '0.5rem'}}>
                            <strong>{fir.fir_number}</strong>
                            <span style={{fontSize: '0.8125rem', color: 'var(--text-secondary)'}}>
                              {fir.filename ? `File: ${fir.filename}` : ''} {fir.police_station ? `| ${fir.police_station}` : ''}
                            </span>
                          </div>
                          {fir.raw_text && (
                            <pre style={{background: '#f8fafc', padding: '0.75rem', borderRadius: 'var(--radius)', fontSize: '0.75rem', maxHeight: '220px', overflow: 'auto', whiteSpace: 'pre-wrap', color: 'var(--text-secondary)'}}>
                              {fir.raw_text}
                            </pre>
                          )}
                        </div>
                      ))}
                    </div>
                  )
                )}

                {activeDetailTab === 'calls' && (
                  caseDetails.calls.length === 0 ? (
                    <p style={{color: 'var(--text-muted)'}}>No call records uploaded for this case yet.</p>
                  ) : (
                    <div className="table-container">
                      <table className="table">
                        <thead>
                          <tr>
                            <th>Caller</th>
                            <th>Receiver</th>
                            <th>Duration (s)</th>
                            <th>Time</th>
                            <th>Towers</th>
                          </tr>
                        </thead>
                        <tbody>
                          {caseDetails.calls.map(c => (
                            <tr key={c.id}>
                              <td>{c.a_party}</td>
                              <td>{c.b_party}</td>
                              <td>{c.call_duration ?? '-'}</td>
                              <td>{c.call_time ? format(new Date(c.call_time), 'yyyy-MM-dd HH:mm') : '-'}</td>
                              <td>{[c.cell_tower_a, c.cell_tower_b].filter(Boolean).join(' -> ') || '-'}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )
                )}

                {activeDetailTab === 'transactions' && (
                  caseDetails.transactions.length === 0 ? (
                    <p style={{color: 'var(--text-muted)'}}>No transactions uploaded for this case yet.</p>
                  ) : (
                    <div className="table-container">
                      <table className="table">
                        <thead>
                          <tr>
                            <th>Sender</th>
                            <th>Receiver</th>
                            <th>Amount</th>
                            <th>Type</th>
                            <th>Time</th>
                          </tr>
                        </thead>
                        <tbody>
                          {caseDetails.transactions.map(t => (
                            <tr key={t.id}>
                              <td>{t.sender_name ? `${t.sender_name} (${t.sender_account})` : t.sender_account}</td>
                              <td>{t.receiver_name ? `${t.receiver_name} (${t.receiver_account})` : t.receiver_account}</td>
                              <td>{t.amount}</td>
                              <td>{t.transaction_type || '-'}</td>
                              <td>{t.transaction_time ? format(new Date(t.transaction_time), 'yyyy-MM-dd HH:mm') : '-'}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )
                )}

                {activeDetailTab === 'entities' && (
                  caseDetails.entities.length === 0 ? (
                    <p style={{color: 'var(--text-muted)'}}>No entities extracted for this case yet.</p>
                  ) : (
                    <div style={{display: 'flex', flexWrap: 'wrap', gap: '0.5rem'}}>
                      {caseDetails.entities.map(ent => (
                        <span key={ent.id} className="badge badge-primary" style={{padding: '0.375rem 0.625rem'}}>
                          {ent.entity_type}: {ent.value}{ent.role && ent.role !== 'unknown' ? ` (${ent.role})` : ''}
                        </span>
                      ))}
                    </div>
                  )
                )}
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