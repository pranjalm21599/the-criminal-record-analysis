import React, { useState, useEffect } from 'react'
import { FileText, Upload as UploadIcon, X, CheckCircle, AlertCircle, Loader2, FileSpreadsheet, FileText as FileTextIcon, Trash2 } from 'lucide-react'
import { useApp } from '../context/AppContext'

const FILE_TYPES = {
  fir: { accept: '.pdf,.txt', label: 'FIR Document (PDF/TXT)', icon: FileTextIcon, color: 'primary' },
  cdr: { accept: '.csv', label: 'Call Detail Records (CSV)', icon: FileSpreadsheet, color: 'secondary' },
  transactions: { accept: '.csv', label: 'Financial Transactions (CSV)', icon: FileSpreadsheet, color: 'warning' },
}

export default function Upload() {
  const { cases, createCase, uploadFir, uploadCdr, uploadTransactions, loading, error, loadCases } = useApp()
  const [activeTab, setActiveTab] = useState('fir')
  const [files, setFiles] = useState({ fir: null, cdr: null, transactions: null })
  const [uploading, setUploading] = useState({ fir: false, cdr: false, transactions: false })
  const [results, setResults] = useState({ fir: null, cdr: null, transactions: null })
  const [selectedCaseId, setSelectedCaseId] = useState('')
  const [newCaseTitle, setNewCaseTitle] = useState('')
  const [creatingCase, setCreatingCase] = useState(false)
  const [dragActive, setDragActive] = useState(false)
  
  useEffect(() => {
    if (cases.length > 0 && !selectedCaseId) {
      setSelectedCaseId(String(cases[0].id))
    }
  }, [cases, selectedCaseId])
  
  const handleFileChange = (type, e) => {
    const file = e.target.files?.[0]
    if (file) {
      setFiles(prev => ({ ...prev, [type]: file }))
      setResults(prev => ({ ...prev, [type]: null }))
    }
    e.target.value = ''
  }

  const handleDrop = (type, e) => {
    e.preventDefault()
    setDragActive(false)
    const file = e.dataTransfer?.files?.[0]
    if (file) {
      setFiles(prev => ({ ...prev, [type]: file }))
      setResults(prev => ({ ...prev, [type]: null }))
    }
  }

  const handleQuickCreateCase = async (e) => {
    e.preventDefault()
    const title = newCaseTitle.trim() || `Investigation Case ${cases.length + 1}`
    setCreatingCase(true)
    try {
      const created = await createCase({ title, description: 'Created from Upload page' })
      if (created?.id) {
        setSelectedCaseId(String(created.id))
        setNewCaseTitle('')
      }
    } catch (err) {
      console.error('Failed to create case:', err)
    } finally {
      setCreatingCase(false)
    }
  }
  
  const removeFile = (type) => {
    setFiles(prev => ({ ...prev, [type]: null }))
    setResults(prev => ({ ...prev, [type]: null }))
  }
  
  const handleUpload = async (type) => {
    if (!files[type]) return
    if (!selectedCaseId) {
      setResults(prev => ({
        ...prev,
        [type]: { success: false, message: 'Please select or create a case first.' },
      }))
      return
    }
    
    setUploading(prev => ({ ...prev, [type]: true }))
    try {
      let result
      switch (type) {
        case 'fir':
          result = await uploadFir(selectedCaseId, files[type])
          break
        case 'cdr':
          result = await uploadCdr(selectedCaseId, files[type])
          break
        case 'transactions':
          result = await uploadTransactions(selectedCaseId, files[type])
          break
      }
      setResults(prev => ({ ...prev, [type]: result }))
      if (result?.success) {
        setFiles(prev => ({ ...prev, [type]: null }))
      }
    } catch (err) {
      console.error(`Upload ${type} failed:`, err)
      setResults(prev => ({
        ...prev,
        [type]: {
          success: false,
          message: err.response?.data?.detail || err.message || 'Upload failed',
        },
      }))
    } finally {
      setUploading(prev => ({ ...prev, [type]: false }))
    }
  }
  
  const renderFileInfo = (file) => {
    if (!file) return null
    const size = (file.size / 1024 / 1024).toFixed(2)

  return (
      <div className="file-item">
        <div className="file-info">
          <div className="file-icon">
            <UploadIcon size={16} />
          </div>
          <div>
            <div className="file-name">{file.name}</div>
            <div className="file-size">{size} MB</div>
          </div>
        </div>
        <button className="btn btn-secondary btn-sm" onClick={() => removeFile(activeTab)}>
          <X size={16} />
        </button>
      </div>
    )
  }
  
  const renderResult = (result) => {
    if (!result) return null
    
    const isSuccess = result.success

  return (
      <div style={{
        marginTop: '1rem', padding: '1rem', borderRadius: 'var(--radius)',
        background: isSuccess ? '#dcfce7' : '#fee2e2',
        border: `1px solid ${isSuccess ? '#86efac' : '#fca5a5'}`
      }}>
        <div style={{display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.5rem'}}>
          {isSuccess ? (
            <CheckCircle size={20} style={{color: '#166534'}} />
          ) : (
            <AlertCircle size={20} style={{color: '#991b1b'}} />
          )}
          <strong>{isSuccess ? 'Upload Successful' : 'Upload Failed'}</strong>
        </div>
        <p style={{fontSize: '0.875rem', color: isSuccess ? '#166534' : '#991b1b'}}>
          {result.message}
        </p>
        {result.warnings?.length > 0 && (
          <div style={{marginTop: '0.75rem', fontSize: '0.75rem'}}>
            <strong>Warnings:</strong>
            <ul style={{marginTop: '0.25rem', paddingLeft: '1.25rem'}}>
              {result.warnings.map((w, i) => <li key={i}>{w}</li>)}
            </ul>
          </div>
        )}
        {result.entities_extracted !== undefined && (
          <div style={{marginTop: '0.5rem', fontSize: '0.875rem'}}>
            Entities extracted: <strong>{result.entities_extracted}</strong>
          </div>
        )}
        {result.records_imported !== undefined && (
          <div style={{marginTop: '0.5rem', fontSize: '0.875rem'}}>
            Records imported: <strong>{result.records_imported}</strong>
          </div>
        )}
      </div>
    )
  }
  
  const ActiveTabIcon = FILE_TYPES[activeTab].icon

  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Upload Evidence</h1>
        <p className="page-subtitle">Upload FIRs, call records, and financial transactions</p>
      </div>
      
      {error && (
        <div style={{background: '#fee2e2', color: '#991b1b', padding: '1rem', borderRadius: 'var(--radius)', marginBottom: '1.5rem'}}>
          {error}
        </div>
      )}
      
      {/* Case Selector */}
      <div className="card" style={{marginBottom: '1.5rem'}}>
        <div className="card-content" style={{display: 'flex', alignItems: 'center', gap: '1rem', flexWrap: 'wrap'}}>
          <label style={{fontWeight: 500, color: 'var(--text-secondary)'}}>Select Case:</label>
          <select
            className="search-input"
            value={selectedCaseId}
            onChange={(e) => setSelectedCaseId(e.target.value)}
            style={{minWidth: '260px', flex: 1}}
          >
            {cases.length === 0 && <option value="">No cases available</option>}
            {cases.map(c => (
              <option key={c.id} value={c.id}>{c.case_number} - {c.title}</option>
            ))}
          </select>
          <form onSubmit={handleQuickCreateCase} style={{display: 'flex', gap: '0.5rem', alignItems: 'center'}}>
            <input
              type="text"
              className="search-input"
              placeholder="New case title..."
              value={newCaseTitle}
              onChange={(e) => setNewCaseTitle(e.target.value)}
              style={{minWidth: '180px'}}
            />
            <button type="submit" className="btn btn-secondary" disabled={creatingCase}>
              {creatingCase ? 'Creating...' : '+ Quick Case'}
            </button>
          </form>
        </div>
      </div>
      
      {/* Tabs */}
      <div className="card">
        <div style={{display: 'flex', borderBottom: '1px solid var(--border)'}}>
          {Object.entries(FILE_TYPES).map(([key, config]) => (
            <button
              key={key}
              onClick={() => setActiveTab(key)}
              style={{
                padding: '1rem 1.5rem', border: 'none', background: 'transparent',
                display: 'flex', alignItems: 'center', gap: '0.5rem',
                fontWeight: 500, color: activeTab === key ? 'var(--primary)' : 'var(--text-secondary)',
                borderBottom: activeTab === key ? '2px solid var(--primary)' : '2px solid transparent',
                cursor: 'pointer', transition: 'all 0.2s'
              }}
            >
              <config.icon size={18} style={{color: activeTab === key ? 'var(--primary)' : 'var(--text-muted)'}} />
              {config.label.split(' ')[0]}
            </button>
          ))}
        </div>
        
        <div className="card-content">
          <div
            className={`upload-zone ${dragActive ? 'drag-active' : ''}`}
            onClick={() => document.getElementById(`file-${activeTab}`)?.click()}
            onDragOver={(e) => { e.preventDefault(); setDragActive(true) }}
            onDragLeave={() => setDragActive(false)}
            onDrop={(e) => handleDrop(activeTab, e)}
          >
            <input
              id={`file-${activeTab}`}
              type="file"
              accept={FILE_TYPES[activeTab].accept}
              onChange={(e) => handleFileChange(activeTab, e)}
              style={{display: 'none'}}
            />
            <ActiveTabIcon className="upload-icon" size={48} />
            <div className="upload-text">
              <strong>Click or drag to upload {FILE_TYPES[activeTab].label}</strong>
            </div>
            <div className="upload-hint">
              Accepted formats: {FILE_TYPES[activeTab].accept.replace('.', '').replace(',', ', ').toUpperCase()}
            </div>
          </div>
          
          {renderFileInfo(files[activeTab])}
          
          {renderResult(results[activeTab])}
          
          {files[activeTab] && (
            <div style={{marginTop: '1.5rem', display: 'flex', gap: '0.5rem', justifyContent: 'center'}}>
              <button
                type="button"
                className="btn btn-primary"
                onClick={() => handleUpload(activeTab)}
                disabled={uploading[activeTab]}
                style={{minWidth: '160px'}}
              >
                {uploading[activeTab] ? (
                  <>
                    <Loader2 size={16} style={{animation: 'spin 1s linear infinite'}} />
                    Uploading...
                  </>
                ) : (
                  <>
                    <UploadIcon size={16} />
                    Upload {FILE_TYPES[activeTab].label.split(' ')[0]}
                  </>
                )}
              </button>
              <button
                className="btn btn-secondary"
                onClick={() => removeFile(activeTab)}
                disabled={uploading[activeTab]}
              >
                <X size={16} /> Cancel
              </button>
            </div>
          )}
        </div>
      </div>
      
      {/* Upload Guide */}
      <div className="card" style={{marginTop: '1.5rem'}}>
        <div className="card-header">
          <div className="card-title">CSV Format Guide</div>
        </div>
        <div className="card-content">
          <div style={{display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '1.5rem'}}>
            <div>
              <h4 style={{fontWeight: 600, marginBottom: '0.5rem', display: 'flex', alignItems: 'center', gap: '0.5rem'}}>
                <FileSpreadsheet size={18} color="var(--secondary)" /> Call Detail Records
              </h4>
              <pre style={{background: '#f8fafc', padding: '1rem', borderRadius: 'var(--radius)', fontSize: '0.75rem', overflow: 'auto', color: 'var(--text-secondary)'}}>
{`caller,receiver,duration,call_time,call_date,cell_tower_a,cell_tower_b,imei_a,imei_b,imsi_a,imsi_b,call_type,roaming
9876543210,9765432108,120,2024-01-15 14:30:00,2024-01-15,TOWER_001,TOWER_002,IMEI1,IMEI2,IMSI1,IMSI2,voice,home
9765432108,9876543210,45,2024-01-15 14:35:00,2024-01-15,TOWER_002,TOWER_001,IMEI2,IMEI1,IMSI2,IMSI1,voice,home`}
              </pre>
              <p style={{fontSize: '0.75rem', color: 'var(--text-muted)', marginTop: '0.5rem'}}>
                Flexible headers: caller/a_party/from, receiver/b_party/to, duration/call_duration, etc.
              </p>
            </div>
            <div>
              <h4 style={{fontWeight: 600, marginBottom: '0.5rem', display: 'flex', alignItems: 'center', gap: '0.5rem'}}>
                <FileSpreadsheet size={18} color="var(--warning)" /> Financial Transactions
              </h4>
              <pre style={{background: '#f8fafc', padding: '1rem', borderRadius: 'var(--radius)', fontSize: '0.75rem', overflow: 'auto', color: 'var(--text-secondary)'}}>
{`sender_account,receiver_account,amount,transaction_time,transaction_date,transaction_type,sender_name,receiver_name,sender_ifsc,receiver_ifsc,reference_number,narration
ACC001,ACC002,50000,2024-01-15 10:30:00,2024-01-15,NEFT,John Doe,Jane Smith,IFSC001,IFSC002,REF123,Payment for services
ACC002,ACC003,950000,2024-01-15 14:00:00,2024-01-15,IMPS,Jane Smith,Bob Wilson,IFSC002,IFSC003,REF124,Transfer`}
              </pre>
              <p style={{fontSize: '0.75rem', color: 'var(--text-muted)', marginTop: '0.5rem'}}>
                Flexible headers: sender/sender_account/from_account, amount/value/txn_amount, etc.
              </p>
            </div>
            <div>
              <h4 style={{fontWeight: 600, marginBottom: '0.5rem', display: 'flex', alignItems: 'center', gap: '0.5rem'}}>
                <FileTextIcon size={18} color="var(--primary)" /> FIR Documents
              </h4>
              <p style={{fontSize: '0.875rem', color: 'var(--text-secondary)', marginBottom: '0.5rem'}}>
                Upload PDF or plain text FIR files. The system will automatically extract:
              </p>
              <ul style={{fontSize: '0.8125rem', color: 'var(--text-secondary)', paddingLeft: '1.25rem', display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.25rem'}}>
                <li>Person names (accused, victim, witness)</li>
                <li>Phone numbers</li>
                <li>Vehicle registrations</li>
                <li>Bank accounts & IFSC codes</li>
                <li>Aadhaar, PAN numbers</li>
                <li>Locations & organizations</li>
                <li>IPC sections & amounts</li>
              </ul>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}