from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from decimal import Decimal


class CallRecordResponse(BaseModel):
    id: int
    case_id: int
    a_party: Optional[str]
    b_party: Optional[str]
    call_duration: Optional[int]
    call_time: Optional[datetime]
    call_date: Optional[datetime]
    cell_tower_a: Optional[str]
    cell_tower_b: Optional[str]
    imei_a: Optional[str]
    imei_b: Optional[str]
    imsi_a: Optional[str]
    imsi_b: Optional[str]
    call_type: Optional[str]
    roaming: Optional[str]
    created_at: datetime
    
    class Config:
        from_attributes = True


class TransactionResponse(BaseModel):
    id: int
    case_id: int
    sender_account: Optional[str]
    receiver_account: Optional[str]
    amount: Optional[Decimal]
    transaction_time: Optional[datetime]
    transaction_date: Optional[datetime]
    transaction_type: Optional[str]
    sender_name: Optional[str]
    receiver_name: Optional[str]
    sender_ifsc: Optional[str]
    receiver_ifsc: Optional[str]
    reference_number: Optional[str]
    narration: Optional[str]
    created_at: datetime
    
    class Config:
        from_attributes = True


class PaginatedResponse(BaseModel):
    items: List[BaseModel]
    total: int
    page: int
    page_size: int
    total_pages: int