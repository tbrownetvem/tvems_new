# app/models/legal_entity_deduction.py
from sqlalchemy import Column, String, Boolean, Numeric, DateTime, JSON
from app.extensions import db
from sqlalchemy.dialects.postgresql import JSONB

class LegalEntityDeduction(db.Model):
    __tablename__ = "legal_entity_deductions"

    # The API returns a GUID for each legal entity deduction.
    id = Column(String, primary_key=True)
    code = Column(String, nullable=True)
    global_deduction_code = Column(String, nullable=True)
    description = Column(String, nullable=True)
    type = Column(String, nullable=True)
    # Store the list of linked deduction codes as JSON.
    linked_deduction_codes = Column(JSONB, nullable=True)
    amount = Column(Numeric, nullable=True)
    rate = Column(Numeric, nullable=True)
    frequency = Column(String, nullable=True)
    is_on_w2 = Column(Boolean, default=False)
    on_hold = Column(Boolean, default=False)
    effective_start_date = Column(DateTime, nullable=True)
    # You might also store the legal entity reference as JSON.
    legal_entity = Column(JSONB, nullable=True)

    def __repr__(self):
        return f"<LegalEntityDeduction {self.code} - {self.description}>"
