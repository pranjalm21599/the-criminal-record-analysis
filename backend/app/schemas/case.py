from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from app.models.case import CaseStatus


class CaseCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None


class CaseUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    status: Optional[CaseStatus] = None


class CaseResponse(BaseModel):
    id: int
    case_number: str
    title: str
    description: Optional[str]
    status: CaseStatus
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class CaseSummary(BaseModel):
    id: int
    case_number: str
    title: str
    status: CaseStatus
    fir_count: int
    call_record_count: int
    transaction_count: int
    entity_count: int
    created_at: datetime
    
    class Config:
        from_attributes = True