import React, { useState, useEffect } from 'react'
import { Routes, Route, NavLink, useLocation } from 'react-router-dom'
import { LayoutDashboard, Network, ListChecks, Upload, BotMessageSquare, MapPin, Wifi, WifiOff, AlertTriangle, CheckCircle, XCircle } from 'lucide-react'
import Overview from './pages/Overview'
import NetworkGraph from './pages/NetworkGraph'
import Cases from './pages/Cases'
import Upload from './pages/Upload'
import Chat from './pages/Chat'
import MapPage from './pages/MapPage'
import './App.css'

const navigation = [
  { name: 'Overview', href: '/', icon: LayoutDashboard },
  { name: 'Network Graph', href: '/graph', icon: Network },
  { name: 'Cases', href: '/cases', icon: ListChecks },
  { name: 'Upload', href: '/upload', icon: Upload },
  { name: 'AI Chat', href: '/chat', icon: BotMessageSquare },
  { name: 'Map', href: '/map', icon: MapPin },
]

function Header() {
  const location = useLocation()
  const [backendStatus, setBackendStatus] = useState('checking')
  
  useEffect(() => {
    checkBackend()
    const interval = setInterval(checkBackend, 30000)
    return () => clearInterval(interval)
  }, [])
  
  const checkBackend = async () => {
    try {
      const res = await fetch('/api/health')
      if (res.ok) {
        const data = await res.json()
        setBackendStatus(data.status === 'healthy' ? 'connected' : 'degraded')
      } else {
        setBackendStatus('degraded')
      }
    } catch {
      setBackendStatus('disconnected')
    }
  }
  
  const statusConfig = {
    connected: { icon: CheckCircle, label: 'All Systems Go', className: 'connected' },
    degraded: { icon: AlertTriangle, label: 'Degraded', className: 'degraded' },
    disconnected: { icon: XCircle, label: 'Backend Offline', className: 'disconnected' },
    checking: { icon: Wifi, label: 'Checking...', className: 'degraded' }
  }
  
  const status = statusConfig[backendStatus]
  const StatusIcon = status.icon
  
  return (
    <header className="header">
      <div className="header-left">
        <div className="logo">
          <div className="logo-icon">
            <Network size={20} />
          </div>
          <span>Criminal Network Analysis</span>
        </div>
        <nav className="nav" aria-label="Main navigation">
          {navigation.map((item) => (
            <NavLink
              key={item.name}
              to={item.href}
              className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}
              end={item.href === '/'}
            >
              <item.icon size={18} style={{display: 'inline-block', marginRight: '0.375rem', verticalAlign: 'middle'}} />
              {item.name}
            </NavLink>
          ))}
        </nav>
      </div>
      <div className="header-right">
        <div className={`status-indicator ${status.className}`}>
          <StatusIcon size={14} />
          <span>{status.label}</span>
        </div>
      </div>
    </header>
  )
}

function App() {
  return (
    <div className="app">
      <Header />
      <main className="main">
        <Routes>
          <Route path="/" element={<Overview />} />
          <Route path="/graph" element={<NetworkGraph />} />
          <Route path="/cases" element={<Cases />} />
          <Route path="/upload" element={<Upload />} />
          <Route path="/chat" element={<Chat />} />
          <Route path="/map" element={<MapPage />} />
        </Routes>
      </main>
    </div>
  )
}

export default App