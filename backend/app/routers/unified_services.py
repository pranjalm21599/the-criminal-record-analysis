import logging
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from app.config import settings
from nlp_service.app.extractors import (
    analyze_cdr_pattern,
    detect_crime_keywords,
    extract_entities,
    extract_fir_header,
    extract_phones,
)
from graph_service.app.graph_builder import GraphBuilder
from analysis_service.app.analyzer import NetworkAnalyzer
from ai_service.app.chat_engine import ChatEngine

logger = logging.getLogger(__name__)

router = APIRouter()

graph_builder: Optional[GraphBuilder] = None
analyzer: Optional[NetworkAnalyzer] = None
chat_engine: Optional[ChatEngine] = None


def init_unified_services() -> None:
    """Initialize graph, analysis, and AI services in the unified API process."""
    global graph_builder, analyzer, chat_engine
    try:
        graph_builder = GraphBuilder(
            settings.NEO4J_URI, settings.NEO4J_USER, settings.NEO4J_PASSWORD
        )
    except Exception as e:
        logger.warning(f"GraphBuilder initialization failed: {e}")

    try:
        analyzer = NetworkAnalyzer(
            settings.NEO4J_URI, settings.NEO4J_USER, settings.NEO4J_PASSWORD
        )
    except Exception as e:
        logger.warning(f"NetworkAnalyzer initialization failed: {e}")

    try:
        chat_engine = ChatEngine(
            gemini_api_key=settings.GEMINI_API_KEY,
            neo4j_uri=settings.NEO4J_URI,
            neo4j_user=settings.NEO4J_USER,
            neo4j_password=settings.NEO4J_PASSWORD,
            graph_service_url=settings.GRAPH_SERVICE_URL,
            analysis_service_url=settings.ANALYSIS_SERVICE_URL,
            backend_url=settings.BACKEND_URL,
            chroma_persist_dir="/tmp/chroma_db",
        )
    except Exception as e:
        logger.warning(f"ChatEngine initialization failed: {e}")


def close_unified_services() -> None:
    """Close Neo4j drivers held by unified services."""
    for svc in (graph_builder, analyzer, chat_engine):
        if svc is not None:
            try:
                svc.close()
            except Exception:
                pass


# ---------- NLP (/extract/*) ----------

class TextInput(BaseModel):
    text: str = Field(..., min_length=1)


class BatchInput(BaseModel):
    texts: List[str] = Field(..., min_length=1)


@router.post("/extract/text", tags=["nlp"])
def extract_text(input_data: TextInput):
    entities = extract_entities(input_data.text)
    header = extract_fir_header(input_data.text)
    crimes = detect_crime_keywords(input_data.text)
    return {
        "entities": entities,
        "header": header,
        "crime_categories": crimes,
        "entity_count": len(entities),
    }


@router.post("/extract/fir/{fir_id}", tags=["nlp"])
def extract_fir(fir_id: int, input_data: TextInput):
    entities = extract_entities(input_data.text)
    header = extract_fir_header(input_data.text)
    crimes = detect_crime_keywords(input_data.text)
    by_type: Dict[str, List[Dict[str, Any]]] = {}
    for ent in entities:
        by_type.setdefault(ent["entity_type"], []).append(ent)
    return {
        "fir_id": fir_id,
        "entities": entities,
        "entities_by_type": by_type,
        "header": header,
        "crime_categories": crimes,
        "entity_count": len(entities),
    }


@router.post("/extract/phones", tags=["nlp"])
def extract_phones_endpoint(input_data: TextInput):
    phones = extract_phones(input_data.text)
    return {
        "phones": [{"value": p.value, "context": p.context} for p in phones],
        "count": len(phones),
    }


@router.post("/extract/cdr", tags=["nlp"])
def extract_cdr(input_data: TextInput):
    return analyze_cdr_pattern(input_data.text)


@router.post("/extract/batch", tags=["nlp"])
def extract_batch(input_data: BatchInput):
    results = []
    for text in input_data.texts:
        entities = extract_entities(text)
        results.append({
            "entities": entities,
            "header": extract_fir_header(text),
            "crime_categories": detect_crime_keywords(text),
            "entity_count": len(entities),
        })
    return {"results": results}


# ---------- Graph (/graph/* & /analytics/*) ----------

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
    sender_name: Optional[str] = None
    receiver_name: Optional[str] = None


class CallRequest(BaseModel):
    caller: str
    receiver: str
    duration: Optional[int] = 0
    timestamp: Optional[str] = None
    case_id: Optional[int] = None
    caller_name: Optional[str] = None
    receiver_name: Optional[str] = None


def _require_graph() -> GraphBuilder:
    if not graph_builder:
        raise HTTPException(status_code=503, detail="Graph builder not initialized")
    return graph_builder


@router.get("/graph/stats", tags=["graph"])
def get_stats():
    return _require_graph().get_stats()


@router.get("/graph/search", tags=["graph"])
def search_entities(q: str = Query(..., min_length=1)):
    results = _require_graph().search(q)
    return {"results": results, "count": len(results)}


@router.get("/graph/person/{name}/network", tags=["graph"])
def get_person_network(name: str, depth: int = Query(2, ge=1, le=4)):
    return _require_graph().get_person_network(name, depth)


@router.get("/graph/shortest-path", tags=["graph"])
def get_shortest_path(person1: str = Query(...), person2: str = Query(...)):
    return _require_graph().get_shortest_path(person1, person2)


@router.get("/graph/full", tags=["graph"])
def get_full_graph(limit: int = Query(500, ge=100, le=2000)):
    return _require_graph().get_full_graph(limit)


@router.post("/graph/build/from-extraction", tags=["graph"])
def build_from_extraction(request: BuildFromExtractionRequest):
    return _require_graph().build_from_extraction(request.model_dump())


@router.post("/graph/transaction", tags=["graph"])
def add_transaction(request: TransactionRequest):
    return _require_graph().add_transaction(request.model_dump())


@router.post("/graph/call", tags=["graph"])
def add_call(request: CallRequest):
    return _require_graph().add_call(request.model_dump())


@router.get("/analytics/overview", tags=["graph"])
def analytics_overview():
    stats = _require_graph().get_stats()
    return {
        "total_nodes": stats["total_nodes"],
        "total_relationships": stats["total_relationships"],
        "nodes_by_type": stats["nodes"],
        "relationships_by_type": stats["relationships"],
    }


@router.get("/analytics/centrality", tags=["graph"])
def analytics_centrality():
    gb = _require_graph()
    with gb.driver.session() as session:
        degree = session.run(
            """
            MATCH (p:Person)
            OPTIONAL MATCH (p)-[r]-()
            RETURN p.name as name, count(r) as degree
            ORDER BY degree DESC
            LIMIT 20
            """
        ).data()
    return {
        "degree_centrality": [{"name": d["name"], "score": d["degree"]} for d in degree],
        "betweenness_centrality": [],
        "closeness_centrality": [],
        "eigenvector_centrality": [],
    }


@router.get("/analytics/communities", tags=["graph"])
def analytics_communities():
    _require_graph()
    return {"communities": []}


# ---------- Analysis (/analysis/*) ----------

def _require_analyzer() -> NetworkAnalyzer:
    if not analyzer:
        raise HTTPException(status_code=503, detail="Analyzer not initialized")
    return analyzer


@router.get("/analysis/centrality", tags=["analysis"])
def get_centrality():
    return _require_analyzer().get_centrality()


@router.get("/analysis/communities", tags=["analysis"])
def get_communities():
    return _require_analyzer().get_communities()


@router.get("/analysis/anomalies/transactions", tags=["analysis"])
def get_transaction_anomalies():
    return _require_analyzer().detect_transaction_anomalies()


@router.get("/analysis/anomalies/calls", tags=["analysis"])
def get_call_anomalies():
    return _require_analyzer().detect_call_anomalies()


@router.get("/analysis/risk/all", tags=["analysis"])
def get_all_risk_scores():
    return {"risk_scores": _require_analyzer().calculate_risk_scores()}


@router.get("/analysis/risk/{person_name}", tags=["analysis"])
def get_person_risk(person_name: str):
    scores = _require_analyzer().calculate_risk_scores()
    for score in scores:
        if score["person"].lower() == person_name.lower():
            return score
    raise HTTPException(status_code=404, detail=f"Person '{person_name}' not found")


@router.post("/analysis/run-full-analysis", tags=["analysis"])
def run_full_analysis():
    return _require_analyzer().run_full_analysis()


# ---------- AI Chat (/chat/*) ----------

class QuestionRequest(BaseModel):
    question: str
    conversation_id: Optional[str] = None


class ChatRequest(BaseModel):
    message: str
    conversation_id: Optional[str] = None


class ResetRequest(BaseModel):
    conversation_id: str


def _require_chat() -> ChatEngine:
    if not chat_engine:
        raise HTTPException(status_code=503, detail="Chat engine not initialized")
    return chat_engine


@router.post("/chat/ask", tags=["ai"])
async def ask_question(request: QuestionRequest):
    return await _require_chat().ask(request.question, request.conversation_id)


@router.post("/chat/", tags=["ai"])
async def chat(request: ChatRequest):
    return await _require_chat().chat(request.message, request.conversation_id)


@router.post("/chat/reset", tags=["ai"])
def reset_conversation(request: ResetRequest):
    return {"success": _require_chat().reset_conversation(request.conversation_id)}


@router.get("/chat/sample-questions", tags=["ai"])
def get_sample_questions():
    return {"questions": _require_chat().get_sample_questions()}
