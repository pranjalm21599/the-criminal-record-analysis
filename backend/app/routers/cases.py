from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Optional
from app.db.postgres import get_db
from app.models import Case, FIR, Entity, CallRecord, Transaction
from app.schemas import CaseCreate, CaseUpdate, CaseResponse, CaseSummary
from app.services.graph_client import graph_client
from app.services.analysis_client import analysis_client

router = APIRouter(prefix="/cases", tags=["cases"])


def generate_case_number(db: Session) -> str:
    """Generate unique case number."""
    count = db.query(Case).count()
    return f"CASE-{count + 1:06d}"


@router.post("/", response_model=CaseResponse, status_code=201)
def create_case(case_data: CaseCreate, db: Session = Depends(get_db)):
    """Create a new case."""
    case = Case(
        case_number=generate_case_number(db),
        title=case_data.title,
        description=case_data.description
    )
    db.add(case)
    db.commit()
    db.refresh(case)
    return case


@router.get("/", response_model=List[CaseSummary])
def list_cases(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db)
):
    """List all cases with summary statistics."""
    cases = db.query(Case).offset(skip).limit(limit).all()
    
    result = []
    for case in cases:
        fir_count = db.query(FIR).filter(FIR.case_id == case.id).count()
        call_count = db.query(CallRecord).filter(CallRecord.case_id == case.id).count()
        txn_count = db.query(Transaction).filter(Transaction.case_id == case.id).count()
        entity_count = db.query(Entity).join(FIR).filter(FIR.case_id == case.id).count()
        
        result.append(CaseSummary(
            id=case.id,
            case_number=case.case_number,
            title=case.title,
            status=case.status,
            fir_count=fir_count,
            call_record_count=call_count,
            transaction_count=txn_count,
            entity_count=entity_count,
            created_at=case.created_at
        ))
    
    return result


@router.get("/{case_id}", response_model=CaseResponse)
def get_case(case_id: int, db: Session = Depends(get_db)):
    """Get a single case by ID."""
    case = db.query(Case).filter(Case.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    return case


@router.get("/{case_id}/summary", response_model=CaseSummary)
def get_case_summary(case_id: int, db: Session = Depends(get_db)):
    """Get case with evidence counts."""
    case = db.query(Case).filter(Case.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    
    fir_count = db.query(FIR).filter(FIR.case_id == case.id).count()
    call_count = db.query(CallRecord).filter(CallRecord.case_id == case.id).count()
    txn_count = db.query(Transaction).filter(Transaction.case_id == case.id).count()
    entity_count = db.query(Entity).join(FIR).filter(FIR.case_id == case.id).count()
    
    return CaseSummary(
        id=case.id,
        case_number=case.case_number,
        title=case.title,
        status=case.status,
        fir_count=fir_count,
        call_record_count=call_count,
        transaction_count=txn_count,
        entity_count=entity_count,
        created_at=case.created_at
    )


@router.patch("/{case_id}", response_model=CaseResponse)
def update_case(case_id: int, case_data: CaseUpdate, db: Session = Depends(get_db)):
    """Update a case."""
    case = db.query(Case).filter(Case.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    
    for field, value in case_data.model_dump(exclude_unset=True).items():
        setattr(case, field, value)
    
    db.commit()
    db.refresh(case)
    return case


@router.delete("/{case_id}")
def delete_case(case_id: int, db: Session = Depends(get_db)):
    """Delete a case and all associated data."""
    case = db.query(Case).filter(Case.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    
    db.delete(case)
    db.commit()
    return {"message": "Case deleted successfully"}