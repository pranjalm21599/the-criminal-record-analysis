from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, Any, List, Optional
from contextlib import asynccontextmanager
import os

from app.analyzer import NetworkAnalyzer

# Global analyzer instance
analyzer: NetworkAnalyzer = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global analyzer
    
    neo4j_uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    neo4j_user = os.getenv("NEO4J_USER", "neo4j")
    neo4j_password = os.getenv("NEO4J_PASSWORD", "cnas_password")
    
    analyzer = NetworkAnalyzer(neo4j_uri, neo4j_user, neo4j_password)
    
    yield
    
    if analyzer:
        analyzer.close()


app = FastAPI(
    title="Criminal Network Analysis System - Analysis Service",
    description="Network analysis and ML using NetworkX and scikit-learn",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health_check():
    neo4j_connected = False
    try:
        if analyzer:
            with analyzer.driver.session() as session:
                session.run("RETURN 1")
            neo4j_connected = True
    except Exception:
        pass
    
    return {
        "status": "healthy" if neo4j_connected else "degraded",
        "service": "analysis_service",
        "port": 8003,
        "neo4j_connected": neo4j_connected
    }


@app.get("/analysis/centrality")
def get_centrality():
    """Get centrality measures."""
    if not analyzer:
        raise HTTPException(status_code=503, detail="Analyzer not initialized")
    return analyzer.get_centrality()


@app.get("/analysis/communities")
def get_communities():
    """Get detected communities."""
    if not analyzer:
        raise HTTPException(status_code=503, detail="Analyzer not initialized")
    return analyzer.get_communities()


@app.get("/analysis/anomalies/transactions")
def get_transaction_anomalies():
    """Get flagged transaction anomalies."""
    if not analyzer:
        raise HTTPException(status_code=503, detail="Analyzer not initialized")
    return analyzer.detect_transaction_anomalies()


@app.get("/analysis/anomalies/calls")
def get_call_anomalies():
    """Get flagged call anomalies."""
    if not analyzer:
        raise HTTPException(status_code=503, detail="Analyzer not initialized")
    return analyzer.detect_call_anomalies()


@app.get("/analysis/risk/all")
def get_all_risk_scores():
    """Get risk scores for all persons."""
    if not analyzer:
        raise HTTPException(status_code=503, detail="Analyzer not initialized")
    return {"risk_scores": analyzer.calculate_risk_scores()}


@app.get("/analysis/risk/{person_name}")
def get_person_risk(person_name: str):
    """Get risk score for a specific person."""
    if not analyzer:
        raise HTTPException(status_code=503, detail="Analyzer not initialized")
    
    scores = analyzer.calculate_risk_scores()
    for score in scores:
        if score['person'].lower() == person_name.lower():
            return score
    
    raise HTTPException(status_code=404, detail=f"Person '{person_name}' not found")


@app.post("/analysis/run-full-analysis")
def run_full_analysis():
    """Trigger full network analysis."""
    if not analyzer:
        raise HTTPException(status_code=503, detail="Analyzer not initialized")
    return analyzer.run_full_analysis()


@app.get("/")
def root():
    return {
        "service": "Criminal Network Analysis System - Analysis Service",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health"
    }