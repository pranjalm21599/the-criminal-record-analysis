from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from app.models.fir import FIRStatus


class FIRResponse(BaseModel):
    id: int
    fir_number: str
    case_id: int
    police_station: Optional[str]
    district: Optional[str]
    state: Optional[str]
    status: FIRStatus
    file_path: Optional[str]
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class FIRWithEntities(FIRResponse):
    entities: List[Dict[str, Any]] = []
    
    class Config:
        from_attributes = True