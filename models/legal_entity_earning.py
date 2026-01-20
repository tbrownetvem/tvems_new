# app/models/legal_entity_earning.py
from sqlalchemy import Column, String, Numeric, Boolean, DateTime, JSON
from app.extensions import db
from sqlalchemy.dialects.postgresql import JSONB

class LegalEntityEarning(db.Model):
    __tablename__ = "legal_entity_earnings"

    # Unique identifier from the API (GUID)
    id = Column(String, primary_key=True)
    code = Column(String, nullable=True)
    global_earning_code = Column(String, nullable=True)
    description = Column(String, nullable=True)
    hours = Column(Numeric, nullable=True)
    amount = Column(Numeric, nullable=True)
    rate = Column(Numeric, nullable=True)
    frequency = Column(String, nullable=True)
    is_on_w2 = Column(Boolean, default=False)
    on_hold = Column(Boolean, default=False)
    effective_start_date = Column(DateTime, nullable=True)
    effective_end_date = Column(DateTime, nullable=True)
    factor = Column(Numeric, nullable=True)
    legal_entity = Column(JSONB, nullable=True)  # For resource reference info

    def __repr__(self):
        return f"<LegalEntityEarning {self.code} - {self.description}>"
