from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Enum as SQLEnum, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.postgres import Base
import enum


class FIRStatus(str, enum.Enum):
    REGISTERED = "registered"
    UNDER_INVESTIGATION = "under_investigation"
    CHARGESHEET_FILED = "chargesheet_filed"
    CLOSED = "closed"


class FIR(Base):
    __tablename__ = "firs"
    
    id = Column(Integer, primary_key=True, index=True)
    fir_number = Column(String(50), unique=True, index=True, nullable=False)
    case_id = Column(Integer, ForeignKey("cases.id", ondelete="CASCADE"), nullable=False)
    police_station = Column(String(255))
    district = Column(String(100))
    state = Column(String(100))
    status = Column(SQLEnum(FIRStatus), default=FIRStatus.REGISTERED)
    raw_text = Column(Text)
    extracted_entities = Column(JSON)  # Store NLP extraction results
    file_path = Column(String(500))  # Path to original uploaded file
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    case = relationship("Case", back_populates="firs")
    entities = relationship("Entity", back_populates="fir", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<FIR {self.fir_number}>"