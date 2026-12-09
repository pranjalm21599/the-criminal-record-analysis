from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Enum as SQLEnum, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.postgres import Base
import enum


class EntityType(str, enum.Enum):
    PERSON = "person"
    PHONE = "phone"
    VEHICLE = "vehicle"
    BANK_ACCOUNT = "bank_account"
    LOCATION = "location"
    ORGANIZATION = "organization"
    FIR = "fir"
    CASE = "case"
    EMAIL = "email"
    AMOUNT = "amount"
    DATE = "date"
    AADHAAR = "aadhaar"
    PAN = "pan"
    IFSC = "ifsc"
    IPC_SECTION = "ipc_section"


class EntityRole(str, enum.Enum):
    ACCUSED = "accused"
    VICTIM = "victim"
    WITNESS = "witness"
    COMPLAINANT = "complainant"
    INVESTIGATING_OFFICER = "investigating_officer"
    ASSOCIATE = "associate"
    UNKNOWN = "unknown"


class Entity(Base):
    __tablename__ = "entities"
    
    id = Column(Integer, primary_key=True, index=True)
    fir_id = Column(Integer, ForeignKey("firs.id", ondelete="CASCADE"), nullable=False)
    entity_type = Column(SQLEnum(EntityType), nullable=False, index=True)
    value = Column(String(500), nullable=False, index=True)
    normalized_value = Column(String(500), index=True)  # For fuzzy matching
    role = Column(SQLEnum(EntityRole), default=EntityRole.UNKNOWN)
    context = Column(Text)  # Surrounding text for evidence
    confidence = Column(Integer, default=100)  # 0-100
    entity_metadata = Column(JSON)  # Additional extracted info
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    fir = relationship("FIR", back_populates="entities")
    
    def __repr__(self):
        return f"<Entity {self.entity_type}: {self.value}>"