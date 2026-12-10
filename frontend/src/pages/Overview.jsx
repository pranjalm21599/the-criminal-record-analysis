import React, { useEffect } from 'react'
import { Users, Phone, CreditCard, MapPin, Building2, FileText, Car, AlertTriangle, TrendingUp, Search, RefreshCw } from 'lucide-react'
import { useApp } from '../context/AppContext'
import { format } from 'date-fns'

const entityIcons = {
  person: Users,
  phone: Phone,
  bank_account: CreditCard,
  location: MapPin,
  organization: Building2,
  fir: FileText,
  vehicle: Car,
  case: FileText,
}

const riskColors = {
  CRITICAL: 'badge-critical',
  HIGH: 'badge-high',
  MEDIUM: 'badge-medium',
  LOW: 'badge-low',
}

function StatCard({ label, value, icon: Icon, color, trend }) {
  return (
    <div className="stat-card">
      <div className={`stat-icon ${color}`}>
        <Icon size={24} />
      </div>
      <div className="stat-info">
        <div className="stat-value">{value}</div>
        <div className="stat-label">{label}</div>
      </div>
    </div>
  )
}

function RiskTable({ riskScores }) {
  if (!riskScores.length) {
    return (
      <div className="empty-state">
        <AlertTriangle className="empty-state-icon" size={48} />
        <div className="empty-state-title">No Risk Data</div>
        <p>Run analysis to calculate risk scores</p>
      </div>
    )
  }
  
  return (
    <div className="table-container">
      <table className="table">
        <thead>
          <tr>
            <th>Rank</th>
            <th>Person</th>
            <th>Score</th>
            <th>Level</th>
            <th>Key Factors</th>
          </tr>
        </thead>
        <tbody>
          {riskScores.slice(0, 15).map((person, index) => (
            <tr key={person.person}>
              <td>{index + 1}</td>
              <td style={{fontWeight: 600}}>{person.person}</td>
              <td>{person.score}</td>
              <td>
                <span className={`badge ${riskColors[person.level] || 'badge-secondary'}`}>
                  {person.level}
                </span>
              </td>
              <td>
                <div style={{fontSize: '0.75rem', color: 'var(--text-secondary)', maxWidth: '300px'}}>
                  {person.factors.slice(0, 2).join('; ')}
                  {person.factors.length > 2 && ` +${person.factors.length - 2} more`}
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function CommunitiesList({ communities }) {
  if (!communities.length) {
    return (
      <div className="empty-state">
        <Users className="empty-state-icon" size={48} />
        <div className="empty-state-title">No Communities Detected</div>
        <p>Run community detection analysis</p>
      </div>
    )
  }
  
  return (
    <div>
      {communities.slice(0, 5).map((community) => (
        <div key={community.community_id} style={{padding: '1rem', borderBottom: '1px solid var(--border)'}}>
          <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.5rem'}}>
            <div style={{fontWeight: 600}}>Community {community.community_id}</div>
            <span className="badge badge-primary">{community.size} members</span>
          </div>
          <div style={{fontSize: '0.875rem', color: 'var(--text-secondary)'}}>
            Ringleader: <strong>{community.ringleader}</strong> | Cohesion: {(community.density * 100).toFixed(1)}%
          </div>
          <div style={{fontSize: '0.75rem', color: 'var(--text-muted)', marginTop: '0.25rem'}}>
            Members: {community.members.slice(0, 5).join(', ')}
            {community.members.length > 5 && ` +${community.members.length - 5} more`}
          </div>
        </div>
      ))}
    </div>
  )
}

function AnomaliesSummary({ transactionAnomalies, callAnomalies }) {
  const txnByType = transactionAnomalies.reduce((acc, a) => {
    acc[a.type] = (acc[a.type] || 0) + 1
    return acc
  }, {})
  
  const callByType = callAnomalies.reduce((acc, a) => {
    acc[a.type] = (acc[a.type] || 0) + 1
    return acc
  }, {})
  
  return (
    <div style={{display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(250px, 1fr))', gap: '1rem'}}>
      <div className="card">
        <div className="card-header">
          <div className="card-title">
            <AlertTriangle className="stat-icon accent" size={20} style={{width: '32px', height: '32px', fontSize: '1rem'}} />
            Transaction Anomalies
          </div>
          <span className="badge badge-accent">{transactionAnomalies.length}</span>
        </div>
        <div className="card-content">
          {Object.entries(txnByType).map(([anomalyType, count]) => (
            <div key={anomalyType} style={{display: 'flex', justifyContent: 'space-between', padding: '0.5rem 0', borderBottom: '1px solid var(--border)'}}>
              <span style={{fontSize: '0.875rem', textTransform: 'capitalize', color: 'var(--text-secondary)'}}>
                {anomalyType.replace(/_/g, ' ')}
              </span>
              <span style={{fontWeight: 600}}>{count}</span>
            </div>
          ))}
          {Object.keys(txnByType).length === 0 && (
            <p style={{color: 'var(--text-muted)', fontSize: '0.875rem'}}>No anomalies detected</p>
          )}
        </div>
      </div>
      
      <div className="card">
        <div className="card-header">
          <div className="card-title">
            <Phone className="stat-icon warning" size={20} style={{width: '32px', height: '32px', fontSize: '1rem'}} />
            Call Anomalies
          </div>
          <span className="badge badge-warning">{callAnomalies.length}</span>
        </div>
        <div className="card-content">
          {Object.entries(callByType).map(([anomalyType, count]) => (
            <div key={anomalyType} style={{display: 'flex', justifyContent: 'space-between', padding: '0.5rem 0', borderBottom: '1px solid var(--border)'}}>
              <span style={{fontSize: '0.875rem', textTransform: 'capitalize', color: 'var(--text-secondary)'}}>
                {anomalyType.replace(/_/g, ' ')}
              </span>
              <span style={{fontWeight: 600}}>{count}</span>
            </div>
          ))}
          {Object.keys(callByType).length === 0 && (
            <p style={{color: 'var(--text-muted)', fontSize: '0.875rem'}}>No anomalies detected</p>
          )}
        </div>
      </div>
    </div>
  )
}

export default function Overview() {
  const { 
    cases, graphStats, riskScores, communities, 
    transactionAnomalies, callAnomalies, 
    loadCases, loadGraphStats, loadAnalysisData 
  } = useApp()
  
  const handleRefresh = async () => {
    await Promise.all([loadCases(), loadGraphStats(), loadAnalysisData()])
  }
  
  const totalEntities = graphStats?.total_nodes || 0
  const totalRelationships = graphStats?.total_relationships || 0
  const personsCount = graphStats?.nodes?.Person || 0
  const phonesCount = graphStats?.nodes?.Phone || 0
  const accountsCount = graphStats?.nodes?.BankAccount || 0
  const criticalCount = riskScores.filter(r => r.level === 'CRITICAL').length
  const highCount = riskScores.filter(r => r.level === 'HIGH').length
  
  return (
    <div>
      <div className="page-header">
        <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '1rem'}}>
          <div>
            <h1 className="page-title">Investigation Overview</h1>
            <p className="page-subtitle">Real-time view of the criminal network analysis</p>
          </div>
          <button className="btn btn-secondary" onClick={handleRefresh}>
            <RefreshCw size={16} /> Refresh
          </button>
        </div>
      </div>
      
      {/* Stat Cards */}
      <div className="stat-grid">
        <StatCard label="Cases" value={cases.length} icon={FileText} color="primary" />
        <StatCard label="Persons" value={personsCount} icon={Users} color="secondary" />
        <StatCard label="Phones" value={phonesCount} icon={Phone} color="primary" />
        <StatCard label="Bank Accounts" value={accountsCount} icon={CreditCard} color="warning" />
        <StatCard label="Critical Risk" value={criticalCount} icon={AlertTriangle} color="accent" />
        <StatCard label="High Risk" value={highCount} icon={TrendingUp} color="warning" />
      </div>
      
      {/* Risk Table & Communities */}
      <div style={{display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1.5rem'}}>
        <div className="card" style={{flex: 1, minWidth: 0}}>
          <div className="card-header">
            <div className="card-title">
              <TrendingUp size={20} style={{marginRight: '0.5rem'}} />
              Top Risk Scores
            </div>
          </div>
          <div className="card-content" style={{padding: 0}}>
            <RiskTable riskScores={riskScores} />
          </div>
        </div>
        
        <div className="card" style={{flex: 1, minWidth: 0}}>
          <div className="card-header">
            <div className="card-title">
              <Users size={20} style={{marginRight: '0.5rem'}} />
              Criminal Communities
            </div>
          </div>
          <div className="card-content" style={{padding: 0}}>
            <CommunitiesList communities={communities} />
          </div>
        </div>
      </div>
      
      {/* Anomalies Summary */}
      <div style={{marginTop: '1.5rem'}}>
        <AnomaliesSummary 
          transactionAnomalies={transactionAnomalies} 
          callAnomalies={callAnomalies} 
        />
      </div>
      
      {/* Quick Actions */}
      <div style={{marginTop: '2rem'}}>
        <h3 style={{fontSize: '1.125rem', fontWeight: 600, marginBottom: '1rem'}}>Quick Actions</h3>
        <div style={{display: 'flex', gap: '1rem', flexWrap: 'wrap'}}>
          <a href="/upload" className="btn btn-primary">
            <FileText size={18} /> Upload New FIR
          </a>
          <a href="/graph" className="btn btn-secondary">
            <Users size={18} /> Explore Network
          </a>
          <a href="/chat" className="btn btn-secondary">
            <Search size={18} /> Ask AI Assistant
          </a>
          <button className="btn btn-secondary" onClick={handleRefresh}>
            <RefreshCw size={18} /> Run Full Analysis
          </button>
        </div>
      </div>
    </div>
  )
}