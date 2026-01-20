# app/models/legal_entity_tax.py
from datetime import datetime
from app.extensions import db


class LegalEntityTax(db.Model):
    __tablename__ = "legal_entity_taxes"

    id = db.Column(db.String, primary_key=True)  # This corresponds to legalEntityTaxId
    legal_entity_id = db.Column(db.Integer, nullable=True)  # From API (an int)
    tax_code = db.Column(db.String, nullable=True)
    description = db.Column(db.String, nullable=True)
    type = db.Column(db.String, nullable=True)  # TaxType enum from API
    tax_auth_code = db.Column(db.String, nullable=True)
    deposit_frequency = db.Column(db.String, nullable=True)
    effective_start_date = db.Column(db.DateTime, nullable=True)
    sequence_number = db.Column(db.Integer, nullable=True)
    rate = db.Column(db.Numeric, nullable=True)
    reciprocity_type = db.Column(db.String, nullable=True)
    offer_dependent_insurance = db.Column(db.Boolean, nullable=True)
    wage_plan = db.Column(db.String, nullable=True)
    item_hold = db.Column(db.String, nullable=True)
    # Optionally, you could add a JSON column for the legalEntity resource reference.
    legal_entity_ref = db.Column(db.JSON, nullable=True)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<LegalEntityTax {self.id} - {self.tax_code}>"

    def to_dict(self):
        return {column.name: getattr(self, column.name) for column in self.__table__.columns}
