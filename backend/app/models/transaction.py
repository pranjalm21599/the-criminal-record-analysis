from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, BigInteger, Float, Text, Numeric
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.postgres import Base


class Transaction(Base):
    __tablename__ = "transactions"
    
    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, ForeignKey("cases.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Transaction details - flexible column names
    sender_account = Column(String(50), index=True)
    receiver_account = Column(String(50), index=True)
    amount = Column(Numeric(15, 2), index=True)
    transaction_time = Column(DateTime(timezone=True), index=True)
    transaction_date = Column(DateTime(timezone=True), index=True)
    transaction_type = Column(String(50))  # NEFT, RTGS, IMPS, UPI, CASH, etc.
    sender_name = Column(String(255))
    receiver_name = Column(String(255))
    sender_ifsc = Column(String(20))
    receiver_ifsc = Column(String(20))
    reference_number = Column(String(100))
    narration = Column(Text)
    
    # Raw row data for reference
    raw_data = Column(Text)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    case = relationship("Case", back_populates="transactions")
    
    def __repr__(self):
        return f"<Transaction {self.sender_account} -> {self.receiver_account}: {self.amount}>"