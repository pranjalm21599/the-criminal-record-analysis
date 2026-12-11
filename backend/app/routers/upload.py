import os
import shutil
import uuid
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Optional
import csv
import io
from datetime import datetime
from decimal import Decimal

from app.db.postgres import get_db
from app.models import Case, FIR, Entity, CallRecord, Transaction, EntityType, EntityRole
from app.schemas import UploadResponse, CDRUploadResponse, TransactionUploadResponse
from app.services.nlp_client import nlp_client
from app.services.graph_client import graph_client
from app.services.entity_cleaner import filter_entities, deduplicate_entities
from app.config import settings

router = APIRouter(prefix="/upload", tags=["upload"])

UPLOAD_DIR = Path(settings.UPLOAD_DIR)
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


def save_upload_file(upload_file: UploadFile, case_id: int) -> str:
    """Save uploaded file to disk."""
    ext = Path(upload_file.filename).suffix
    filename = f"{case_id}_{uuid.uuid4().hex}{ext}"
    file_path = UPLOAD_DIR / filename
    
    with file_path.open("wb") as buffer:
        shutil.copyfileobj(upload_file.file, buffer)
    
    return str(file_path)


def extract_text_from_pdf(file_path: str) -> str:
    """Extract text from PDF file."""
    try:
        from pypdf import PdfReader
        reader = PdfReader(file_path)
        text = ""
        for page in reader.pages:
            text += page.extract_text() + "\n"
        return text
    except Exception:
        return ""


def parse_fir_header(text: str) -> dict:
    """Parse FIR header information from text."""
    result = {
        "fir_number": None,
        "police_station": None,
        "district": None,
        "state": None
    }
    
    lines = text.split('\n')[:20]  # Check first 20 lines
    
    for line in lines:
        line_lower = line.lower().strip()
        
        # FIR Number patterns
        if 'fir no' in line_lower or 'fir number' in line_lower or 'cr no' in line_lower:
            parts = line.split(':')
            if len(parts) > 1:
                result["fir_number"] = parts[1].strip()
        
        # Police Station
        if 'police station' in line_lower or 'ps ' == line_lower[:3]:
            parts = line.split(':')
            if len(parts) > 1:
                result["police_station"] = parts[1].strip()
        
        # District
        if 'district' in line_lower:
            parts = line.split(':')
            if len(parts) > 1:
                result["district"] = parts[1].strip()
        
        # State
        if 'state' in line_lower:
            parts = line.split(':')
            if len(parts) > 1:
                result["state"] = parts[1].strip()
    
    return result


@router.post("/fir", response_model=UploadResponse)
async def upload_fir(
    case_id: int = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """
    Upload an FIR file (PDF or text).
    This drives the entire pipeline: save -> extract -> clean -> graph -> analyze.
    """
    # Verify case exists
    case = db.query(Case).filter(Case.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    
    # Validate file type by content_type or extension (Windows browsers may send octet-stream)
    ext = Path(file.filename or "").suffix.lower()
    allowed_types = {"application/pdf", "text/plain"}
    if file.content_type not in allowed_types and ext not in {".pdf", ".txt"}:
        raise HTTPException(status_code=400, detail="Only PDF and text files allowed")
    
    # Save file
    file_path = save_upload_file(file, case_id)
    
    # Extract text
    if ext == ".pdf" or file.content_type == "application/pdf":
        text = extract_text_from_pdf(file_path)
    else:
        # Read from saved file since file pointer is at EOF after saving
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            text = f.read()
    
    if not text.strip():
        return UploadResponse(
            success=False,
            message="Could not extract text from file",
            warnings=["Empty or unreadable file"]
        )
    
    # Parse FIR header
    header_info = parse_fir_header(text)
    fir_number = header_info["fir_number"] or f"FIR-{case_id}-{uuid.uuid4().hex[:8]}"
    
    # Create FIR record
    fir = FIR(
        fir_number=fir_number,
        case_id=case_id,
        police_station=header_info["police_station"],
        district=header_info["district"],
        state=header_info["state"],
        raw_text=text,
        file_path=file_path
    )
    db.add(fir)
    db.commit()
    db.refresh(fir)
    
    warnings = []
    
    # Step 1: NLP Extraction
    nlp_result = await nlp_client.extract_from_text(text)
    entities = nlp_result.get("entities", [])
    
    if nlp_result.get("error"):
        warnings.append(f"NLP warning: {nlp_result['error']}")
    
    # Step 2: Clean and resolve entities
    cleaned_entities = filter_entities(entities, text)
    cleaned_entities = deduplicate_entities(cleaned_entities)
    
    # Step 3: Save entities to database
    entity_objects = []
    for ent_data in cleaned_entities:
        try:
            ent_type = EntityType(ent_data["entity_type"])
        except ValueError:
            continue
        try:
            ent_role = EntityRole(ent_data.get("role") or EntityRole.UNKNOWN.value)
        except ValueError:
            ent_role = EntityRole.UNKNOWN
        entity = Entity(
            fir_id=fir.id,
            entity_type=ent_type,
            value=ent_data["value"],
            normalized_value=ent_data.get("normalized_value", ent_data["value"].lower()),
            role=ent_role,
            context=ent_data.get("context"),
            confidence=ent_data.get("confidence", 100),
            entity_metadata=ent_data.get("entity_metadata")
        )
        entity_objects.append(entity)
    
    db.add_all(entity_objects)
    db.commit()
    
    # Update FIR with extracted entities for reference
    fir.extracted_entities = [{"type": e["entity_type"], "value": e["value"]} for e in cleaned_entities]
    db.commit()
    
    # Step 4: Build graph (async, non-blocking)
    extraction_data = {
        "fir_id": fir.id,
        "case_id": case_id,
        "text": text,
        "entities": cleaned_entities
    }
    
    graph_result = await graph_client.build_from_extraction(extraction_data)
    if not graph_result.get("success"):
        warnings.append(f"Graph build warning: {graph_result.get('error')}")
    
    return UploadResponse(
        success=True,
        message="FIR uploaded and processed successfully",
        fir_id=fir.id,
        case_id=case_id,
        entities_extracted=len(cleaned_entities),
        warnings=warnings
    )


def detect_csv_dialect(file_content: str) -> csv.Dialect:
    """Detect CSV dialect."""
    sniffer = csv.Sniffer()
    try:
        return sniffer.sniff(file_content[:1024])
    except Exception:
        return csv.excel


CDR_MAPPINGS = {
    'caller': 'a_party',
    'a_party': 'a_party',
    'from': 'a_party',
    'from_number': 'a_party',
    'receiver': 'b_party',
    'b_party': 'b_party',
    'to': 'b_party',
    'to_number': 'b_party',
    'duration': 'call_duration',
    'call_duration': 'call_duration',
    'duration_seconds': 'call_duration',
    'call_time': 'call_time',
    'time': 'call_time',
    'date': 'call_date',
    'call_date': 'call_date',
    'tower_a': 'cell_tower_a',
    'cell_tower_a': 'cell_tower_a',
    'tower_b': 'cell_tower_b',
    'cell_tower_b': 'cell_tower_b',
    'imei_a': 'imei_a',
    'imei_b': 'imei_b',
    'imsi_a': 'imsi_a',
    'imsi_b': 'imsi_b',
    'call_type': 'call_type',
    'type': 'call_type',
    'roaming': 'roaming',
}

TXN_MAPPINGS = {
    'sender': 'sender_account',
    'sender_account': 'sender_account',
    'from_account': 'sender_account',
    'receiver': 'receiver_account',
    'receiver_account': 'receiver_account',
    'to_account': 'receiver_account',
    'amount': 'amount',
    'value': 'amount',
    'txn_amount': 'amount',
    'transaction_amount': 'amount',
    'amount_inr': 'amount',
    'time': 'transaction_time',
    'transaction_time': 'transaction_time',
    'date': 'transaction_date',
    'transaction_date': 'transaction_date',
    'txn_type': 'transaction_type',
    'transaction_type': 'transaction_type',
    'sender_name': 'sender_name',
    'receiver_name': 'receiver_name',
    'sender_ifsc': 'sender_ifsc',
    'ifsc_code': 'sender_ifsc',
    'receiver_ifsc': 'receiver_ifsc',
    'ref_no': 'reference_number',
    'reference_number': 'reference_number',
    'narration': 'narration',
    'description': 'narration',
}


def normalize_header(header: str, kind: str = "cdr") -> str:
    """Normalize CSV header to standard field names for CDR or transaction CSVs."""
    header = header.strip().lower().replace(' ', '_').replace('-', '_')
    mappings = TXN_MAPPINGS if kind == "transaction" else CDR_MAPPINGS
    return mappings.get(header, header)


def parse_datetime(value: str) -> Optional[datetime]:
    """Parse datetime from various formats."""
    if not value:
        return None
    
    formats = [
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%d/%m/%Y %H:%M:%S",
        "%d/%m/%Y %H:%M",
        "%d-%m-%Y %H:%M:%S",
        "%d-%m-%Y %H:%M",
        "%Y-%m-%d",
        "%d/%m/%Y",
        "%d-%m-%Y",
        "%H:%M:%S",
        "%H:%M",
    ]
    
    for fmt in formats:
        try:
            return datetime.strptime(value.strip(), fmt)
        except ValueError:
            continue
    
    return None


@router.post("/call-records", response_model=CDRUploadResponse)
async def upload_call_records(
    case_id: int = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """Upload CDR CSV file."""
    case = db.query(Case).filter(Case.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    
    if not (file.filename or "").lower().endswith('.csv'):
        raise HTTPException(status_code=400, detail="Only CSV files allowed")
    
    content = await file.read()
    text = content.decode("utf-8-sig", errors="ignore")
    
    # Detect dialect and parse
    dialect = detect_csv_dialect(text)
    reader = csv.DictReader(io.StringIO(text), dialect=dialect)
    
    # Normalize headers
    if reader.fieldnames:
        reader.fieldnames = [normalize_header(h, "cdr") for h in reader.fieldnames]
    
    records_imported = 0
    warnings = []
    
    for row in reader:
        try:
            call_date_str = row.get('call_date')
            call_time_str = row.get('call_time')
            if call_date_str and call_time_str and len(call_time_str.strip()) <= 8:
                call_time_dt = parse_datetime(f"{call_date_str} {call_time_str}")
            else:
                call_time_dt = parse_datetime(call_time_str)
            call_record = CallRecord(
                case_id=case_id,
                a_party=row.get('a_party'),
                b_party=row.get('b_party'),
                call_duration=int(row['call_duration']) if row.get('call_duration') else None,
                call_time=call_time_dt,
                call_date=parse_datetime(call_date_str),
                cell_tower_a=row.get('cell_tower_a'),
                cell_tower_b=row.get('cell_tower_b'),
                imei_a=row.get('imei_a'),
                imei_b=row.get('imei_b'),
                imsi_a=row.get('imsi_a'),
                imsi_b=row.get('imsi_b'),
                call_type=row.get('call_type'),
                roaming=row.get('roaming'),
                raw_data=str(row)
            )
            db.add(call_record)
            records_imported += 1
            await graph_client.add_call({
                "caller": row.get('a_party'),
                "receiver": row.get('b_party'),
                "duration": int(row['call_duration']) if row.get('call_duration') else 0,
                "timestamp": f"{call_date_str or ''} {call_time_str or ''}".strip() or None,
                "case_id": case_id,
                "caller_name": row.get('caller_name'),
                "receiver_name": row.get('receiver_name'),
            })
        except Exception as e:
            warnings.append(f"Skipped row: {str(e)}")
    
    db.commit()
    
    return CDRUploadResponse(
        success=True,
        message=f"Imported {records_imported} call records",
        case_id=case_id,
        records_imported=records_imported,
        warnings=warnings
    )


@router.post("/transactions", response_model=TransactionUploadResponse)
async def upload_transactions(
    case_id: int = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """Upload transaction CSV file."""
    case = db.query(Case).filter(Case.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    
    if not (file.filename or "").lower().endswith('.csv'):
        raise HTTPException(status_code=400, detail="Only CSV files allowed")
    
    content = await file.read()
    text = content.decode("utf-8-sig", errors="ignore")
    
    dialect = detect_csv_dialect(text)
    reader = csv.DictReader(io.StringIO(text), dialect=dialect)
    
    if reader.fieldnames:
        reader.fieldnames = [normalize_header(h, "transaction") for h in reader.fieldnames]
    
    records_imported = 0
    warnings = []
    
    for row in reader:
        try:
            amount_str = row.get('amount', '').replace(',', '').strip()
            amount = Decimal(amount_str) if amount_str else None
            
            txn_date_str = row.get('transaction_date')
            txn_time_str = row.get('transaction_time')
            if txn_date_str and txn_time_str and len(txn_time_str.strip()) <= 8:
                txn_time_dt = parse_datetime(f"{txn_date_str} {txn_time_str}")
            else:
                txn_time_dt = parse_datetime(txn_time_str)
            transaction = Transaction(
                case_id=case_id,
                sender_account=row.get('sender_account'),
                receiver_account=row.get('receiver_account'),
                amount=amount,
                transaction_time=txn_time_dt,
                transaction_date=parse_datetime(txn_date_str),
                transaction_type=row.get('transaction_type'),
                sender_name=row.get('sender_name'),
                receiver_name=row.get('receiver_name'),
                sender_ifsc=row.get('sender_ifsc'),
                receiver_ifsc=row.get('receiver_ifsc'),
                reference_number=row.get('reference_number'),
                narration=row.get('narration'),
                raw_data=str(row)
            )
            db.add(transaction)
            records_imported += 1
            
            # Also add to graph
            txn_data = {
                "sender_account": row.get('sender_account'),
                "receiver_account": row.get('receiver_account'),
                "amount": float(amount) if amount else 0,
                "timestamp": row.get('transaction_time') or row.get('transaction_date'),
                "case_id": case_id,
                "sender_name": row.get('sender_name'),
                "receiver_name": row.get('receiver_name'),
            }
            await graph_client.add_transaction(txn_data)
            
        except Exception as e:
            warnings.append(f"Skipped row: {str(e)}")
    
    db.commit()
    
    return TransactionUploadResponse(
        success=True,
        message=f"Imported {records_imported} transactions",
        case_id=case_id,
        records_imported=records_imported,
        warnings=warnings
    )