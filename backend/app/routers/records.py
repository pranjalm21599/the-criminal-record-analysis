from pathlib import Path
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Optional
from datetime import datetime
from app.db.postgres import get_db
from app.models import CallRecord, Transaction, FIR, Entity, EntityType
from app.schemas import CallRecordResponse, TransactionResponse, EntityResponse, SearchResult

router = APIRouter(prefix="/records", tags=["records"])


@router.get("/calls", response_model=List[CallRecordResponse])
def get_call_records(
    case_id: Optional[int] = Query(None),
    a_party: Optional[str] = Query(None),
    b_party: Optional[str] = Query(None),
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db)
):
    """Get call records with optional filters."""
    query = db.query(CallRecord)
    
    if case_id:
        query = query.filter(CallRecord.case_id == case_id)
    if a_party:
        query = query.filter(CallRecord.a_party == a_party)
    if b_party:
        query = query.filter(CallRecord.b_party == b_party)
    if start_date:
        query = query.filter(CallRecord.call_time >= start_date)
    if end_date:
        query = query.filter(CallRecord.call_time <= end_date)
    
    return query.order_by(CallRecord.call_time.desc()).offset(skip).limit(limit).all()


@router.get("/transactions", response_model=List[TransactionResponse])
def get_transactions(
    case_id: Optional[int] = Query(None),
    sender_account: Optional[str] = Query(None),
    receiver_account: Optional[str] = Query(None),
    min_amount: Optional[float] = Query(None),
    max_amount: Optional[float] = Query(None),
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db)
):
    """Get transactions with optional filters."""
    query = db.query(Transaction)
    
    if case_id:
        query = query.filter(Transaction.case_id == case_id)
    if sender_account:
        query = query.filter(Transaction.sender_account == sender_account)
    if receiver_account:
        query = query.filter(Transaction.receiver_account == receiver_account)
    if min_amount is not None:
        query = query.filter(Transaction.amount >= min_amount)
    if max_amount is not None:
        query = query.filter(Transaction.amount <= max_amount)
    if start_date:
        query = query.filter(Transaction.transaction_time >= start_date)
    if end_date:
        query = query.filter(Transaction.transaction_time <= end_date)
    
    return query.order_by(Transaction.transaction_time.desc()).offset(skip).limit(limit).all()


@router.get("/firs", response_model=List[dict])
def get_firs(
    case_id: Optional[int] = Query(None),
    db: Session = Depends(get_db)
):
    """Get FIRs with optional case filter."""
    query = db.query(FIR)
    
    if case_id:
        query = query.filter(FIR.case_id == case_id)
    
    firs = query.all()
    return [
        {
            "id": f.id,
            "fir_number": f.fir_number,
            "case_id": f.case_id,
            "police_station": f.police_station,
            "district": f.district,
            "state": f.state,
            "status": f.status.value if f.status else None,
            "filename": Path(f.file_path).name if f.file_path else None,
            "file_path": f.file_path,
            "raw_text": f.raw_text,
            "extracted_entities": f.extracted_entities or [],
            "created_at": f.created_at
        }
        for f in firs
    ]


@router.get("/entities", response_model=SearchResult)
def search_entities(
    q: Optional[str] = Query(None),
    entity_type: Optional[str] = Query(None),
    case_id: Optional[int] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db)
):
    """Search entities by value or list entities for a case."""
    query = db.query(Entity)
    
    if case_id:
        query = query.join(FIR).filter(FIR.case_id == case_id)
    
    if q and q.strip():
        # Try exact match first
        entities = query.filter(func.lower(Entity.normalized_value) == q.lower()).all()
        # If no exact match, try partial match
        if not entities:
            entities = query.filter(Entity.normalized_value.ilike(f"%{q.lower()}%")).all()
    else:
        entities = query.all()
    
    # Filter by entity type if specified
    if entity_type:
        try:
            et = EntityType(entity_type)
            entities = [e for e in entities if e.entity_type == et]
        except ValueError:
            pass
    
    entities = entities[:limit]
    
    return SearchResult(
        entities=[EntityResponse.model_validate(e) for e in entities],
        total=len(entities)
    )


@router.get("/stats")
def get_record_stats(case_id: Optional[int] = Query(None), db: Session = Depends(get_db)):
    """Get record statistics."""
    query_base = db.query(CallRecord)
    if case_id:
        query_base = query_base.filter(CallRecord.case_id == case_id)
    call_count = query_base.count()
    
    query_base = db.query(Transaction)
    if case_id:
        query_base = query_base.filter(Transaction.case_id == case_id)
    txn_count = query_base.count()
    
    query_base = db.query(FIR)
    if case_id:
        query_base = query_base.filter(FIR.case_id == case_id)
    fir_count = query_base.count()
    
    query_base = db.query(Entity)
    if case_id:
        query_base = query_base.join(FIR).filter(FIR.case_id == case_id)
    entity_count = query_base.count()
    
    # Entity breakdown
    entity_types = db.query(Entity.entity_type, func.count(Entity.id)).group_by(Entity.entity_type)
    if case_id:
        entity_types = entity_types.join(FIR).filter(FIR.case_id == case_id)
    entity_breakdown = {e[0].value: e[1] for e in entity_types.all()}
    
    return {
        "call_records": call_count,
        "transactions": txn_count,
        "firs": fir_count,
        "entities": entity_count,
        "entity_breakdown": entity_breakdown
    }