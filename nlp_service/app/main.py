from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from contextlib import asynccontextmanager

from app.extractors import (
    extract_entities,
    extract_fir_header,
    analyze_cdr_pattern,
    detect_crime_keywords,
    SPACY_AVAILABLE,
    extract_phones,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


app = FastAPI(
    title="Criminal Network Analysis System - NLP Service",
    description="Entity extraction using spaCy NER and regex patterns",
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


class TextInput(BaseModel):
    text: str = Field(..., min_length=1)


class BatchInput(BaseModel):
    texts: List[str] = Field(..., min_length=1)


class FIRExtractionRequest(BaseModel):
    fir_id: int
    text: str


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "nlp_service",
        "port": 8001,
        "spacy_available": SPACY_AVAILABLE,
        "model": "en_core_web_sm" if SPACY_AVAILABLE else "not loaded"
    }


@app.post("/extract/text")
def extract_text(input_data: TextInput):
    """Extract entities from raw text."""
    entities = extract_entities(input_data.text)
    header = extract_fir_header(input_data.text)
    crimes = detect_crime_keywords(input_data.text)
    
    return {
        "entities": entities,
        "header": header,
        "crime_categories": crimes,
        "entity_count": len(entities)
    }


@app.post("/extract/fir/{fir_id}")
def extract_fir(fir_id: int, input_data: TextInput):
    """Full structured FIR extraction."""
    entities = extract_entities(input_data.text)
    header = extract_fir_header(input_data.text)
    crimes = detect_crime_keywords(input_data.text)
    
    # Group entities by type
    by_type = {}
    for ent in entities:
        etype = ent["entity_type"]
        if etype not in by_type:
            by_type[etype] = []
        by_type[etype].append(ent)
    
    return {
        "fir_id": fir_id,
        "entities": entities,
        "entities_by_type": by_type,
        "header": header,
        "crime_categories": crimes,
        "entity_count": len(entities)
    }


@app.post("/extract/phones")
def extract_phones_endpoint(input_data: TextInput):
    """Extract only phone numbers."""
    phones = extract_phones(input_data.text)
    return {
        "phones": [
            {"value": p.value, "context": p.context}
            for p in phones
        ],
        "count": len(phones)
    }


@app.post("/extract/cdr")
def extract_cdr(input_data: TextInput):
    """Analyze CDR patterns."""
    result = analyze_cdr_pattern(input_data.text)
    return result


@app.post("/extract/batch")
def extract_batch(input_data: BatchInput):
    """Batch extract entities from multiple texts."""
    results = []
    for text in input_data.texts:
        entities = extract_entities(text)
        header = extract_fir_header(text)
        crimes = detect_crime_keywords(text)
        results.append({
            "entities": entities,
            "header": header,
            "crime_categories": crimes,
            "entity_count": len(entities)
        })
    return {"results": results}


@app.get("/")
def root():
    return {
        "service": "Criminal Network Analysis System - NLP Service",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health",
        "spacy_available": SPACY_AVAILABLE
    }