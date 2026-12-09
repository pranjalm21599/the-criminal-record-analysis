from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


class UploadResponse(BaseModel):
    success: bool
    message: str
    fir_id: Optional[int] = None
    case_id: Optional[int] = None
    entities_extracted: Optional[int] = 0
    warnings: List[str] = []


class CDRUploadResponse(BaseModel):
    success: bool
    message: str
    case_id: int
    records_imported: int
    warnings: List[str] = []


class TransactionUploadResponse(BaseModel):
    success: bool
    message: str
    case_id: int
    records_imported: int
    warnings: List[str] = []


class EntityResponse(BaseModel):
    id: int
    entity_type: str
    value: str
    normalized_value: Optional[str]
    role: str
    context: Optional[str]
    confidence: int
    metadata: Optional[Dict[str, Any]]
    created_at: datetime
    
    class Config:
        from_attributes = True


class SearchResult(BaseModel):
    entities: List[EntityResponse]
    total: int