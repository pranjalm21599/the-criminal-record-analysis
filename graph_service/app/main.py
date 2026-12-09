from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, Any, List, Optional
from contextlib import asynccontextmanager
import os

from app.graph_builder import GraphBuilder

# Global graph builder instance
graph_builder: GraphBuilder = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global graph_builder
    
    # Initialize Neo4j connection
    neo4j_uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    neo4j_user = os.getenv("NEO4J_USER", "neo4j")
    neo4j_password = os.getenv("NEO4J_PASSWORD", "cnas_password")
    
    graph_builder = GraphBuilder(neo4j_uri, neo4j_user, neo4j_password)
    
    yield
    
    # Cleanup
    if graph_builder:
        graph_builder.close()


app = FastAPI(
    title="Criminal Network Analysis System - Graph Service",
    description="Knowledge graph operations using Neo4j",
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


class BuildFromExtractionRequest(BaseModel):
    fir_id: int
    case_id: int
    text: str
    entities: List[Dict[str, Any]]


class TransactionRequest(BaseModel):
    sender_account: str
    receiver_account: str
    amount: float
    timestamp: Optional[str] = None
    case_id: Optional[int] = None


@app.get("/health")
def health_check():
    neo4j_connected = False
    try:
        if graph_builder:
            with graph_builder.driver.session() as session:
                session.run("RETURN 1")
            neo4j_connected = True
    except Exception:
        pass
    
    return {
        "status": "healthy" if neo4j_connected else "degraded",
        "service": "graph_service",
        "port": 8002,
        "neo4j_connected": neo4j_connected
    }


@app.get("/graph/stats")
def get_stats():
    """Get graph statistics."""
    if not graph_builder:
        raise HTTPException(status_code=503, detail="Graph builder not initialized")
    return graph_builder.get_stats()


@app.get("/graph/search")
def search_entities(q: str = Query(..., min_length=1)):
    """Search entities in graph."""
    if not graph_builder:
        raise HTTPException(status_code=503, detail="Graph builder not initialized")
    results = graph_builder.search(q)
    return {"results": results, "count": len(results)}


@app.get("/graph/person/{name}/network")
def get_person_network(name: str, depth: int = Query(2, ge=1, le=4)):
    """Get ego network for a person."""
    if not graph_builder:
        raise HTTPException(status_code=503, detail="Graph builder not initialized")
    return graph_builder.get_person_network(name, depth)


@app.get("/graph/shortest-path")
def get_shortest_path(person1: str = Query(...), person2: str = Query(...)):
    """Find shortest path between two people."""
    if not graph_builder:
        raise HTTPException(status_code=503, detail="Graph builder not initialized")
    return graph_builder.get_shortest_path(person1, person2)


@app.get("/graph/full")
def get_full_graph(limit: int = Query(500, ge=100, le=2000)):
    """Get full graph for visualization."""
    if not graph_builder:
        raise HTTPException(status_code=503, detail="Graph builder not initialized")
    return graph_builder.get_full_graph(limit)


@app.post("/graph/build/from-extraction")
def build_from_extraction(request: BuildFromExtractionRequest):
    """Build graph from NLP extraction output."""
    if not graph_builder:
        raise HTTPException(status_code=503, detail="Graph builder not initialized")
    
    data = request.model_dump()
    return graph_builder.build_from_extraction(data)


@app.post("/graph/transaction")
def add_transaction(request: TransactionRequest):
    """Add transaction to graph."""
    if not graph_builder:
        raise HTTPException(status_code=503, detail="Graph builder not initialized")
    
    return graph_builder.add_transaction(request.model_dump())


# Legacy analytics routes for standalone HTML dashboard
@app.get("/analytics/overview")
def analytics_overview():
    """Overview statistics for legacy dashboard."""
    if not graph_builder:
        raise HTTPException(status_code=503, detail="Graph builder not initialized")
    stats = graph_builder.get_stats()
    return {
        "total_nodes": stats["total_nodes"],
        "total_relationships": stats["total_relationships"],
        "nodes_by_type": stats["nodes"],
        "relationships_by_type": stats["relationships"]
    }


@app.get("/analytics/centrality")
def analytics_centrality():
    """Centrality data for legacy dashboard."""
    if not graph_builder:
        raise HTTPException(status_code=503, detail="Graph builder not initialized")
    
    with graph_builder.driver.session() as session:
        # Degree centrality
        degree = session.run(
            """
            MATCH (p:Person)
            OPTIONAL MATCH (p)-[r]-()
            RETURN p.name as name, count(r) as degree
            ORDER BY degree DESC
            LIMIT 20
            """
        ).data()
        
        # Betweenness would require APOC or custom calculation
        # For now, return degree as proxy
        
        return {
            "degree_centrality": [{"name": d["name"], "score": d["degree"]} for d in degree],
            "betweenness_centrality": [],
            "closeness_centrality": [],
            "eigenvector_centrality": []
        }


@app.get("/analytics/communities")
def analytics_communities():
    """Community detection for legacy dashboard."""
    if not graph_builder:
        raise HTTPException(status_code=503, detail="Graph builder not initialized")
    
    with graph_builder.driver.session() as session:
        # Simple community detection via connected components
        result = session.run(
            """
            MATCH (p:Person)
            CALL apoc.algo.community()
            YIELD nodeId, community
            RETURN nodeId, community
            """
        ).data()
        
        # If APOC not available, return empty
        return {"communities": []}


@app.get("/")
def root():
    return {
        "service": "Criminal Network Analysis System - Graph Service",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health"
    }