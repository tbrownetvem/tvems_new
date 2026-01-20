# app/models/earning_amount.py
from sqlalchemy import Column, Float, ForeignKey, DateTime, String
from sqlalchemy.orm import relationship
from app.extensions import db  # unified (was app.app_factory.db)

class EarningAmount(db.Model):
    __tablename__ = "earning_amounts"

    id = Column(String, primary_key=True)
    earning_id = Column(String, ForeignKey("employee_earnings.id", ondelete="CASCADE"), nullable=False)
    rate = Column(Float, nullable=True)
    amount = Column(Float, nullable=True)
    factor = Column(Float, nullable=True)
    effective_start_date = Column(DateTime, nullable=True)
    effective_end_date = Column(DateTime, nullable=True)

    earning = relationship("EmployeeEarning", back_populates="amounts")

    def __repr__(self):
        return f"<EarningAmount {self.amount}>"
