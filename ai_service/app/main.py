from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, Any, List, Optional
from contextlib import asynccontextmanager
import os

from app.chat_engine import ChatEngine

# Global chat engine instance
chat_engine: ChatEngine = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global chat_engine
    
    gemini_api_key = os.getenv("GEMINI_API_KEY", "")
    neo4j_uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    neo4j_user = os.getenv("NEO4J_USER", "neo4j")
    neo4j_password = os.getenv("NEO4J_PASSWORD", "cnas_password")
    graph_service_url = os.getenv("GRAPH_SERVICE_URL", "http://localhost:8002")
    analysis_service_url = os.getenv("ANALYSIS_SERVICE_URL", "http://localhost:8003")
    backend_url = os.getenv("BACKEND_URL", "http://localhost:8000")
    chroma_persist_dir = os.getenv("CHROMA_PERSIST_DIR", "/app/chroma_db")
    
    chat_engine = ChatEngine(
        gemini_api_key=gemini_api_key,
        neo4j_uri=neo4j_uri,
        neo4j_user=neo4j_user,
        neo4j_password=neo4j_password,
        graph_service_url=graph_service_url,
        analysis_service_url=analysis_service_url,
        backend_url=backend_url,
        chroma_persist_dir=chroma_persist_dir
    )
    
    yield
    
    if chat_engine:
        chat_engine.close()


app = FastAPI(
    title="Criminal Network Analysis System - AI Service",
    description="Grounded Q&A using Gemini and evidence retrieval",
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


class QuestionRequest(BaseModel):
    question: str
    conversation_id: Optional[str] = None


class ChatRequest(BaseModel):
    message: str
    conversation_id: Optional[str] = None


class ResetRequest(BaseModel):
    conversation_id: str


@app.get("/health")
def health_check():
    gemini_configured = bool(os.getenv("GEMINI_API_KEY") and os.getenv("GEMINI_API_KEY") != "your-gemini-api-key-here")
    return {
        "status": "healthy" if gemini_configured else "degraded",
        "service": "ai_service",
        "port": 8004,
        "gemini_configured": gemini_configured
    }


@app.post("/chat/ask")
async def ask_question(request: QuestionRequest):
    """Single question with evidence retrieval."""
    if not chat_engine:
        raise HTTPException(status_code=503, detail="Chat engine not initialized")
    
    result = await chat_engine.ask(request.question, request.conversation_id)
    return result


@app.post("/chat/")
async def chat(request: ChatRequest):
    """Multi-turn chat with memory."""
    if not chat_engine:
        raise HTTPException(status_code=503, detail="Chat engine not initialized")
    
    result = await chat_engine.chat(request.message, request.conversation_id)
    return result


@app.post("/chat/reset")
def reset_conversation(request: ResetRequest):
    """Reset a conversation."""
    if not chat_engine:
        raise HTTPException(status_code=503, detail="Chat engine not initialized")
    
    success = chat_engine.reset_conversation(request.conversation_id)
    return {"success": success}


@app.get("/chat/sample-questions")
def get_sample_questions():
    """Get sample questions for the UI."""
    if not chat_engine:
        raise HTTPException(status_code=503, detail="Chat engine not initialized")
    
    return {"questions": chat_engine.get_sample_questions()}


@app.get("/")
def root():
    return {
        "service": "Criminal Network Analysis System - AI Service",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health"
    }