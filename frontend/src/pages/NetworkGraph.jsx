import React, { useEffect, useRef, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import cytoscape from 'cytoscape'
import coseBilkent from 'cytoscape-cose-bilkent'
import dagre from 'cytoscape-dagre'
import { Search, Target, ZoomIn, ZoomOut, RotateCcw, Maximize2, Minimize2, Users, Phone, CreditCard, MapPin, Building2, FileText, Car, Info, X } from 'lucide-react'
import { useApp } from '../context/AppContext'

// Register Cytoscape extensions
cytoscape.use(coseBilkent)
cytoscape.use(dagre)

const nodeStyles = {
  person: { color: '#1e40af', shape: 'ellipse', icon: Users },
  phone: { color: '#059669', shape: 'rectangle', icon: Phone },
  bank_account: { color: '#d97706', shape: 'diamond', icon: CreditCard },
  location: { color: '#7c3aed', shape: 'round-rectangle', icon: MapPin },
  organization: { color: '#db2777', shape: 'hexagon', icon: Building2 },
  fir: { color: '#dc2626', shape: 'triangle', icon: FileText },
  vehicle: { color: '#64748b', shape: 'vee', icon: Car },
  case: { color: '#0891b2', shape: 'tag', icon: FileText },
}

const defaultStyle = { color: '#64748b', shape: 'ellipse', icon: Info }

export default function NetworkGraph() {
  const [searchParams] = useSearchParams()
  const cyRef = useRef(null)
  const containerRef = useRef(null)
  const graphSectionRef = useRef(null)
  const [selectedNode, setSelectedNode] = useState(null)
  const [searchQuery, setSearchQuery] = useState('')
  const [searchResults, setSearchResults] = useState([])
  const [layoutType, setLayoutType] = useState('cose-bilkent')
  const [loading, setLoading] = useState(false)
  const [isFullscreen, setIsFullscreen] = useState(false)
  const { getFullGraph, getPersonNetwork, getShortestPath, searchEntities, riskScores } = useApp()

  useEffect(() => {
    const handleFullscreenChange = () => {
      const active = Boolean(document.fullscreenElement)
      setIsFullscreen(active)
      setTimeout(() => {
        cyRef.current?.resize()
        cyRef.current?.fit(50)
      }, 100)
    }
    const handleKeyDown = (e) => {
      if (e.key === 'Escape' && isFullscreen && !document.fullscreenElement) {
        setIsFullscreen(false)
        setTimeout(() => {
          cyRef.current?.resize()
          cyRef.current?.fit(50)
        }, 100)
      }
    }
    document.addEventListener('fullscreenchange', handleFullscreenChange)
    window.addEventListener('keydown', handleKeyDown)
    return () => {
      document.removeEventListener('fullscreenchange', handleFullscreenChange)
      window.removeEventListener('keydown', handleKeyDown)
    }
  }, [isFullscreen])

  const toggleFullscreen = async () => {
    const el = graphSectionRef.current
    if (!el) return
    if (!isFullscreen) {
      setIsFullscreen(true)
      try {
        if (el.requestFullscreen) {
          await el.requestFullscreen()
        }
      } catch {
        // Fallback to CSS fixed fullscreen
      }
      setTimeout(() => {
        cyRef.current?.resize()
        cyRef.current?.fit(50)
      }, 100)
    } else {
      setIsFullscreen(false)
      try {
        if (document.fullscreenElement && document.exitFullscreen) {
          await document.exitFullscreen()
        }
      } catch {
        // Ignore if not in native fullscreen
      }
      setTimeout(() => {
        cyRef.current?.resize()
        cyRef.current?.fit(50)
      }, 100)
    }
  }
  
  // Initialize Cytoscape
  useEffect(() => {
    if (cyRef.current || !containerRef.current) return
    
    const cy = cytoscape({
      container: containerRef.current,
      elements: [],
      style: [
        {
          selector: 'node',
          style: {
            'label': 'data(label)',
            'font-size': '10px',
            'font-family': 'Inter, sans-serif',
            'font-weight': 500,
            'text-valign': 'bottom',
            'text-halign': 'center',
            'text-margin-y': 8,
            'background-color': 'data(color)',
            'border-width': 2,
            'border-color': '#fff',
            'width': 'mapData(weight, 0, 10, 20, 60)',
            'height': 'mapData(weight, 0, 10, 20, 60)',
            'shape': 'data(shape)',
            'overlay-padding': 4,
            'z-index': 10,
          }
        },
        {
          selector: 'node:selected',
          style: {
            'border-width': 4,
            'border-color': '#fbbf24',
            'z-index': 100,
          }
        },
        {
          selector: 'node.highlighted',
          style: {
            'border-width': 3,
            'border-color': '#fbbf24',
          }
        },
        {
          selector: 'edge',
          style: {
            'width': 'mapData(weight, 0, 5, 1, 4)',
            'line-color': '#94a3b8',
            'target-arrow-shape': 'triangle',
            'target-arrow-color': '#94a3b8',
            'curve-style': 'bezier',
            'label': 'data(edgeLabel)',
            'font-size': '8px',
            'font-family': 'Inter, sans-serif',
            'color': '#64748b',
            'text-background-color': '#fff',
            'text-background-opacity': 0.8,
            'text-background-padding': '2px',
            'text-background-shape': 'round-rectangle',
          }
        },
        {
          selector: 'edge.highlighted',
          style: {
            'line-color': '#fbbf24',
            'target-arrow-color': '#fbbf24',
            'width': 4,
            'z-index': 50,
          }
        },
        {
          selector: '.shared-phone',
          style: {
            'line-color': '#f59e0b',
            'target-arrow-color': '#f59e0b',
            'line-style': 'dashed',
          }
        },
        {
          selector: '.co-accused',
          style: {
            'line-color': '#ef4444',
            'target-arrow-color': '#ef4444',
            'width': 3,
          }
        }
      ],
      layout: {
        name: 'cose-bilkent',
        animate: true,
        animationDuration: 500,
        nodeDimensionsIncludeLabels: true,
        idealEdgeLength: 100,
        nodeOverlap: 20,
        refresh: 20,
        fit: true,
        padding: 50,
        randomize: false,
        componentSpacing: 100,
        nodeRepulsion: 400000,
        edgeElasticity: 100,
        nestingFactor: 5,
        gravity: 80,
        numIter: 1000,
        initialTemp: 200,
        coolingFactor: 0.95,
        minTemp: 1,
      },
      minZoom: 0.1,
      maxZoom: 2,
      zoomingEnabled: true,
      userZoomingEnabled: true,
      panningEnabled: true,
      userPanningEnabled: true,
      boxSelectionEnabled: true,
      selectionType: 'single',
    })
    
    cyRef.current = cy
    
    // Event handlers
    cy.on('tap', 'node', (evt) => {
      const node = evt.target
      setSelectedNode({
        id: node.id(),
        label: node.data('label'),
        type: node.data('type'),
        ...node.data()
      })
    })
    
    cy.on('tap', (evt) => {
      if (evt.target === cy) {
        setSelectedNode(null)
      }
    })
    
    cy.on('cxttap', 'node', (evt) => {
      evt.target.select()
      centerOnNode(evt.target.id())
    })
    
    // Load initial graph
    loadGraph()
    
    return () => {
      cy.destroy()
      cyRef.current = null
    }
  }, [])
  
  const loadGraph = async () => {
    setLoading(true)
    try {
      const personParam = searchParams.get('person')
      if (personParam) {
        setSearchQuery(personParam)
        const data = await getPersonNetwork(personParam, 2)
        if (data?.nodes?.length) {
          updateGraph(data)
          return
        }
      }
      const data = await getFullGraph(500)
      updateGraph(data)
    } catch (err) {
      console.error('Failed to load graph:', err)
    } finally {
      setLoading(false)
    }
  }
  
  const updateGraph = (data) => {
    const cy = cyRef.current
    if (!cy) return
    
    const elements = []
    const seenNodeIds = new Set()
    const seenEdgeIds = new Set()
    
    // Add nodes
    data.nodes?.forEach(node => {
      if (!node?.id || seenNodeIds.has(node.id)) return
      seenNodeIds.add(node.id)
      const style = nodeStyles[node.type?.toLowerCase()] || defaultStyle
      elements.push({
        group: 'nodes',
        data: {
          id: node.id,
          label: node.label || node.id,
          type: node.type,
          color: style.color,
          shape: style.shape,
          weight: node.properties?.weight || 1,
          ...node.properties
        }
      })
    })
    
    // Add edges
    data.edges?.forEach(edge => {
      if (!edge?.source || !edge?.target) return
      if (!seenNodeIds.has(edge.source) || !seenNodeIds.has(edge.target)) return
      const edgeId = `${edge.source}-${edge.target}-${edge.type}`
      if (seenEdgeIds.has(edgeId)) return
      seenEdgeIds.add(edgeId)

      const classes = []
      if (edge.type?.includes('SHARES_PHONE') || edge.type?.includes('SHARES_ACCOUNT')) {
        classes.push('shared-phone')
      }
      if (edge.type === 'CO_ACCUSED_WITH') {
        classes.push('co-accused')
      }
      
      elements.push({
        group: 'edges',
        data: {
          id: edgeId,
          source: edge.source,
          target: edge.target,
          type: edge.type,
          edgeLabel: edge.type?.replace(/_/g, ' '),
          weight: edge.properties?.weight || 1,
        },
        classes: classes.join(' ')
      })
    })
    
    cy.elements().remove()
    if (elements.length > 0) {
      cy.add(elements)
      cy.layout({ name: layoutType, fit: true, padding: 50 }).run()
    }
  }
  
  const centerOnNode = (nodeId) => {
    const cy = cyRef.current
    if (!cy) return
    const node = cy.getElementById(nodeId)
    if (node.length) {
      cy.animate({ center: { eles: node }, zoom: 1.5 }, { duration: 500 })
    }
  }
  
  const handleSearch = async (e) => {
    e.preventDefault()
    if (!searchQuery.trim()) return
    
    try {
      const results = await searchEntities(searchQuery)
      setSearchResults(results.entities || [])
      if (results.entities?.length) {
        const first = results.entities[0]
        const targetId = cyRef.current?.getElementById(first.value)?.length ? first.value : first.id
        centerOnNode(targetId)
      }
    } catch (err) {
      console.error('Search failed:', err)
    }
  }
  
  const handleResultClick = (entity) => {
    setSearchResults([])
    const targetId = cyRef.current?.getElementById(entity.value)?.length ? entity.value : entity.id
    centerOnNode(targetId)
    const node = cyRef.current?.getElementById(targetId)
    if (node?.length) {
      node.select()
      setSelectedNode({
        id: targetId,
        label: entity.value,
        type: entity.entity_type,
        ...entity
      })
    } else {
      handleCenterOnPerson(entity.value)
    }
  }
  
  const handleLayoutChange = (newLayout) => {
    setLayoutType(newLayout)
    const cy = cyRef.current
    if (cy) {
      cy.layout({ name: newLayout, fit: true, padding: 50 }).run()
    }
  }
  
  const handleCenterOnPerson = async (personName) => {
    setLoading(true)
    try {
      const data = await getPersonNetwork(personName, 2)
      updateGraph(data)
    } catch (err) {
      console.error('Failed to load person network:', err)
    } finally {
      setLoading(false)
    }
  }
  
  // Top persons for quick access
  const topPersons = riskScores.slice(0, 10)
  const SelectedNodeIcon = (selectedNode && nodeStyles[selectedNode.type?.toLowerCase()]?.icon) || defaultStyle.icon
  
  return (
    <div style={{display: 'flex', flexDirection: 'column', height: 'calc(100vh - 160px)', minHeight: '600px'}}>
      <div
        ref={graphSectionRef}
        style={
          isFullscreen
            ? {
                position: 'fixed',
                inset: 0,
                zIndex: 9999,
                background: 'var(--background, #f8fafc)',
                padding: '1rem',
                display: 'flex',
                flexDirection: 'column',
              }
            : { display: 'flex', flexDirection: 'column', flex: 1, minHeight: 0 }
        }
      >
        {/* Toolbar */}
        <div style={{display: 'flex', gap: '1rem', marginBottom: '1rem', flexWrap: 'wrap', alignItems: 'center'}}>
          <form onSubmit={handleSearch} style={{position: 'relative', flex: 1, minWidth: '250px', display: 'flex', gap: '0.5rem'}}>
            <Search size={18} style={{position: 'absolute', left: '12px', top: '50%', transform: 'translateY(-50%)', color: 'var(--text-muted)'}} />
            <input
              type="text"
              className="search-input"
              placeholder="Search person, phone, account..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              style={{paddingLeft: '40px'}}
            />
            {searchResults.length > 0 && (
              <div style={{position: 'absolute', top: '100%', left: 0, right: 0, background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 'var(--radius)', marginTop: '4px', maxHeight: '200px', overflow: 'auto', zIndex: 100, boxShadow: 'var(--shadow-lg)'}}>
                {searchResults.map((entity) => (
                  <div key={entity.id} onClick={() => handleResultClick(entity)} style={{padding: '0.75rem 1rem', cursor: 'pointer', borderBottom: '1px solid var(--border)'}}>
                    <div style={{fontWeight: 500}}>{entity.value}</div>
                    <div style={{fontSize: '0.75rem', color: 'var(--text-muted)', textTransform: 'capitalize'}}>
                      {entity.entity_type?.replace(/_/g, ' ')}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </form>
          
          <div style={{display: 'flex', gap: '0.5rem', flexWrap: 'wrap'}}>
            <select 
              value={layoutType} 
              onChange={(e) => handleLayoutChange(e.target.value)}
              className="search-input"
              style={{width: 'auto', padding: '0.5rem 2rem 0.5rem 1rem'}}
            >
              <option value="cose-bilkent">CoSE-Bilkent (Force)</option>
              <option value="dagre">Dagre (Hierarchical)</option>
              <option value="circle">Circle</option>
              <option value="grid">Grid</option>
            </select>
            
            <button
              className="btn btn-secondary"
              onClick={() => cyRef.current?.zoom({ level: (cyRef.current.zoom() || 1) * 1.25, renderedPosition: { x: (containerRef.current?.clientWidth || 600) / 2, y: (containerRef.current?.clientHeight || 400) / 2 } })}
              title="Zoom in"
            >
              <ZoomIn size={18} />
            </button>
            <button
              className="btn btn-secondary"
              onClick={() => cyRef.current?.zoom({ level: (cyRef.current.zoom() || 1) * 0.8, renderedPosition: { x: (containerRef.current?.clientWidth || 600) / 2, y: (containerRef.current?.clientHeight || 400) / 2 } })}
              title="Zoom out"
            >
              <ZoomOut size={18} />
            </button>
            <button className="btn btn-secondary" onClick={() => cyRef.current?.fit(50)} title="Fit to view">
              <Target size={18} />
            </button>
            <button className="btn btn-secondary" onClick={() => cyRef.current?.layout({name: layoutType, fit: true, padding: 50}).run()} title="Relayout">
              <RotateCcw size={18} />
            </button>
            <button className="btn btn-secondary" onClick={loadGraph} disabled={loading} title="Reload graph">
              <RotateCcw size={18} style={{animation: loading ? 'spin 1s linear infinite' : 'none'}} />
            </button>
            <button
              className="btn btn-primary"
              onClick={toggleFullscreen}
              title={isFullscreen ? 'Exit fullscreen' : 'Fullscreen view'}
            >
              {isFullscreen ? <Minimize2 size={18} /> : <Maximize2 size={18} />}
              <span style={{marginLeft: '0.35rem'}}>{isFullscreen ? 'Exit Fullscreen' : 'Fullscreen'}</span>
            </button>
          </div>
        </div>
        
        {/* Graph Container */}
        <div 
          ref={containerRef} 
          className="network-container cytoscape-container"
          style={{flex: 1, position: 'relative', minHeight: isFullscreen ? 0 : '480px', height: isFullscreen ? '100%' : undefined}}
        >
          {loading && (
            <div className="loading" style={{position: 'absolute', top: 0, left: 0, right: 0, bottom: 0, background: 'rgba(255,255,255,0.9)', zIndex: 1000}}>
              <div className="spinner" />
              Loading graph...
            </div>
          )}

          {isFullscreen && selectedNode && (
            <div
              className="card"
              style={{
                position: 'absolute',
                left: '1rem',
                bottom: '1rem',
                zIndex: 1001,
                width: '300px',
                maxWidth: 'calc(100vw - 2rem)',
                boxShadow: 'var(--shadow-lg)',
              }}
            >
              <div className="card-header" style={{display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '0.75rem 1rem'}}>
                <div style={{fontWeight: 600}}>{selectedNode.label}</div>
                <button className="btn btn-secondary btn-sm" onClick={() => setSelectedNode(null)}>
                  <X size={14} />
                </button>
              </div>
              <div className="card-content" style={{padding: '0.75rem 1rem'}}>
                <span className="badge badge-primary">{selectedNode.type}</span>
              </div>
            </div>
          )}
        </div>
      </div>
      
      {/* Side Panel */}
      <div style={{display: 'flex', gap: '1.5rem', marginTop: '1rem', flexWrap: 'wrap'}}>
        {/* Selected Node Info */}
        <div className="card" style={{flex: 1, minWidth: '300px', maxWidth: '400px'}}>
          <div className="card-header">
            <div className="card-title">
              <Info size={20} style={{marginRight: '0.5rem'}} />
              Selected Entity
            </div>
          </div>
          <div className="card-content">
            {selectedNode ? (
              <div>
                <div style={{display: 'flex', alignItems: 'center', gap: '0.75rem', marginBottom: '1rem'}}>
                  <div style={{
                    width: '40px', height: '40px', borderRadius: 'var(--radius)',
                    background: nodeStyles[selectedNode.type?.toLowerCase()]?.color || '#64748b',
                    display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'white'
                  }}>
                    <SelectedNodeIcon size={20} />
                  </div>
                  <div>
                    <div style={{fontSize: '1.125rem', fontWeight: 600}}>{selectedNode.label}</div>
                    <span className="badge badge-primary">{selectedNode.type}</span>
                  </div>
                </div>
                <div style={{fontSize: '0.875rem', color: 'var(--text-secondary)'}}>
                  {Object.entries(selectedNode).filter(([k]) => !['id', 'label', 'type', 'color', 'shape', 'weight', 'icon'].includes(k)).map(([key, value]) => (
                    <div key={key} style={{marginBottom: '0.25rem'}}>
                      <span style={{fontWeight: 500, textTransform: 'capitalize'}}>{key.replace(/_/g, ' ')}:</span> {' '}
                      {typeof value === 'object' ? JSON.stringify(value) : value}
                    </div>
                  ))}
                </div>
              </div>
            ) : (
              <div className="empty-state">
                <Target className="empty-state-icon" size={48} />
                <div className="empty-state-title">No Entity Selected</div>
                <p>Click a node to see details</p>
              </div>
            )}
          </div>
        </div>
        
        {/* Quick Access - Top Risk Persons */}
        <div className="card" style={{flex: 1, minWidth: '250px'}}>
          <div className="card-header">
            <div className="card-title">
              <Users size={20} style={{marginRight: '0.5rem'}} />
              Top Risk Persons
            </div>
          </div>
          <div className="card-content" style={{padding: '0.5rem'}}>
            {topPersons.length > 0 ? (
              topPersons.map((person, index) => (
                <button
                  key={person.person}
                  onClick={() => handleCenterOnPerson(person.person)}
                  style={{
                    width: '100%', textAlign: 'left', padding: '0.5rem 0.75rem',
                    borderRadius: 'var(--radius)', border: 'none', background: 'transparent',
                    display: 'flex', alignItems: 'center', gap: '0.5rem', cursor: 'pointer',
                    color: 'var(--text-primary)', fontSize: '0.875rem',
                    transition: 'background 0.2s'
                  }}
                  onMouseEnter={(e) => e.target.style.background = 'var(--surface-hover)'}
                  onMouseLeave={(e) => e.target.style.background = 'transparent'}
                >
                  <span style={{fontWeight: 600, minWidth: '24px'}}>{index + 1}.</span>
                  <span style={{flex: 1, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis'}}>
                    {person.person}
                  </span>
                  <span className={`badge ${riskColors[person.level] || 'badge-secondary'}`} style={{fontSize: '0.625rem'}}>
                    {person.score}
                  </span>
                </button>
              ))
            ) : (
              <div className="empty-state" style={{padding: '1rem'}}>
                <Users className="empty-state-icon" size={32} />
                <p style={{fontSize: '0.875rem'}}>No risk data available</p>
              </div>
            )}
          </div>
        </div>
        
        {/* Legend */}
        <div className="card" style={{flex: 1, minWidth: '200px'}}>
          <div className="card-header">
            <div className="card-title">Legend</div>
          </div>
          <div className="card-content" style={{padding: '0.5rem'}}>
            <div style={{display: 'flex', flexDirection: 'column', gap: '0.5rem', fontSize: '0.8125rem'}}>
              {Object.entries(nodeStyles).map(([type, style]) => (
                <div key={type} style={{display: 'flex', alignItems: 'center', gap: '0.5rem'}}>
                  <div style={{
                    width: '16px', height: '16px', borderRadius: '3px',
                    background: style.color,
                    clipPath: type === 'person' ? 'ellipse(50% 50% at 50% 50%)' :
                              type === 'phone' ? 'none' :
                              type === 'bank_account' ? 'polygon(50% 0%, 100% 50%, 50% 100%, 0% 50%)' :
                              type === 'location' ? 'none' : 'none'
                  }} />
                  <span style={{textTransform: 'capitalize', color: 'var(--text-secondary)'}}>{type.replace(/_/g, ' ')}</span>
                </div>
              ))}
              <div style={{borderTop: '1px solid var(--border)', marginTop: '0.5rem', paddingTop: '0.5rem', display: 'flex', flexDirection: 'column', gap: '0.375rem', fontSize: '0.75rem'}}>
                <div style={{display: 'flex', alignItems: 'center', gap: '0.5rem'}}>
                  <div style={{width: '20px', height: '2px', background: '#ef4444'}} />
                  <span>Co-accused</span>
                </div>
                <div style={{display: 'flex', alignItems: 'center', gap: '0.5rem'}}>
                  <div style={{width: '20px', height: '2px', background: '#f59e0b', borderTop: '1px dashed #f59e0b'}} />
                  <span>Shared Phone/Account</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

const riskColors = {
  CRITICAL: 'badge-critical',
  HIGH: 'badge-high',
  MEDIUM: 'badge-medium',
  LOW: 'badge-low',
}