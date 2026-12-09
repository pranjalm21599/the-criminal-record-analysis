from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, BigInteger, Float, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.postgres import Base


class CallRecord(Base):
    __tablename__ = "call_records"
    
    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, ForeignKey("cases.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Call details - flexible column names to handle varied CSV headers
    a_party = Column(String(20), index=True)  # Caller
    b_party = Column(String(20), index=True)  # Receiver
    call_duration = Column(Integer)  # Seconds
    call_time = Column(DateTime(timezone=True), index=True)
    call_date = Column(DateTime(timezone=True), index=True)
    cell_tower_a = Column(String(100))
    cell_tower_b = Column(String(100))
    imei_a = Column(String(20))
    imei_b = Column(String(20))
    imsi_a = Column(String(20))
    imsi_b = Column(String(20))
    call_type = Column(String(20))  # voice, sms, data
    roaming = Column(String(10))
    
    # Raw row data for reference
    raw_data = Column(Text)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    case = relationship("Case", back_populates="call_records")
    
    def __repr__(self):
        return f"<CallRecord {self.a_party} -> {self.b_party}>"