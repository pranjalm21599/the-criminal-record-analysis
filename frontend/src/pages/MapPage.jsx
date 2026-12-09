import React from 'react'
import { MapPin, AlertCircle, Info, Code, Github } from 'lucide-react'

export default function MapPage() {
  return (
    <div style={{display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', minHeight: '60vh', padding: '2rem', textAlign: 'center'}}>
      <div style={{maxWidth: '600px'}}>
        <div style={{width: '80px', height: '80px', borderRadius: '50%', background: '#fef3c7', display: 'flex', alignItems: 'center', justifyContent: 'center', margin: '0 auto 1.5rem'}}>
          <MapPin size={40} color="#d97706" />
        </div>
        
        <h2 style={{fontSize: '1.5rem', fontWeight: 600, marginBottom: '1rem', color: 'var(--text-primary)'}}>
          Map View - Coming Soon
        </h2>
        
        <p style={{fontSize: '1rem', color: 'var(--text-secondary)', marginBottom: '1.5rem', lineHeight: 1.6}}>
          The Map page is currently under development. Location nodes exist in the knowledge graph 
          (extracted from FIRs and other documents), but geocoding functionality to convert 
          place names into map coordinates has not been implemented yet.
        </p>
        
        <div style={{background: '#f8fafc', border: '1px solid var(--border)', borderRadius: 'var(--radius-lg)', padding: '1.5rem', marginBottom: '1.5rem', textAlign: 'left'}}>
          <h3 style={{fontWeight: 600, marginBottom: '1rem', display: 'flex', alignItems: 'center', gap: '0.5rem'}}>
            <Info size={20} color="var(--secondary)" />
            Technical Details
          </h3>
          <ul style={{color: 'var(--text-secondary)', lineHeight: 1.8, paddingLeft: '1.25rem'}}>
            <li>Location entities are extracted from FIRs using NER (spaCy) and regex patterns</li>
            <li>Locations are stored as <code style={{background: 'var(--surface)', padding: '0.125rem 0.375rem', borderRadius: '4px'}}>Location</code> nodes in Neo4j</li>
            <li>Each location is linked to FIRs, persons, and other entities via <code style={{background: 'var(--surface)', padding: '0.125rem 0.375rem', borderRadius: '4px'}}>MENTIONED_IN</code> relationships</li>
            <li>Geocoding would require integration with a service like Nominatim, Google Maps, or Mapbox</li>
          </ul>
        </div>
        
        <div style={{background: '#eff6ff', border: '1px solid #bfdbfe', borderRadius: 'var(--radius-lg)', padding: '1.5rem', textAlign: 'left'}}>
          <h3 style={{fontWeight: 600, marginBottom: '0.75rem', display: 'flex', alignItems: 'center', gap: '0.5rem'}}>
            <Github size={20} color="var(--primary)" />
            Implementation Roadmap
          </h3>
          <ol style={{color: 'var(--text-secondary)', lineHeight: 2, paddingLeft: '1.25rem'}}>
            <li>Add geocoding service (Nominatim/OpenStreetMap for free tier)</li>
            <li>Create background job to geocode location nodes on creation</li>
            <li>Store latitude/longitude on Location nodes</li>
            <li>Build map visualization using Leaflet or MapLibre GL</li>
            <li>Add clustering for multiple entities at same location</li>
            <li>Implement heatmap view for crime density</li>
            <li>Add temporal animation for location-based events</li>
          </ol>
        </div>
        
        <p style={{marginTop: '1.5rem', fontSize: '0.875rem', color: 'var(--text-muted)'}}>
          This feature is unbuilt, not broken. Location data exists in the graph — 
          it just needs coordinates and a map renderer.
        </p>
      </div>
    </div>
  )
}