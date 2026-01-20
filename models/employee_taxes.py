# app/models/employee_taxes.py
from __future__ import annotations

from sqlalchemy.dialects.postgresql import JSONB
from app.extensions import db


class EmployeeTax(db.Model):
    __tablename__ = "employee_taxes"

    id = db.Column(db.String, primary_key=True)  # Paycor GUID
    employee_id = db.Column(db.String, db.ForeignKey("employees.id", ondelete="CASCADE"), nullable=True, index=True)
    legal_entity_tax_id = db.Column(db.String, nullable=True)
    tax_code = db.Column(db.String, nullable=True)
    description = db.Column(db.String, nullable=True)
    tax_type = db.Column(db.String, nullable=True)
    reciprocity_type = db.Column(db.String, nullable=True)
    filing_status = db.Column(JSONB, nullable=True)
    withholding_effective_start_date = db.Column(db.DateTime, nullable=True)
    block_date = db.Column(db.DateTime, nullable=True)
    non_resident_alien = db.Column(db.String, nullable=True)
    is_probationary_employee = db.Column(db.Boolean, nullable=True)
    occupational_code = db.Column(db.String, nullable=True)
    geographic_code = db.Column(db.String, nullable=True)
    soc_code = db.Column(db.String, nullable=True)
    seasonal_code = db.Column(db.String, nullable=True)
    county_code = db.Column(db.String, nullable=True)
    spouse_work = db.Column(db.String, nullable=True)
    dependent_insurance_eligible = db.Column(db.String, nullable=True)
    dependent_insurance_eligible_date = db.Column(db.DateTime, nullable=True)
    applicable_birthyear = db.Column(db.Integer, nullable=True)
    adjust_withholding = db.Column(db.String, nullable=True)
    amount = db.Column(db.Numeric, nullable=True)
    percentage = db.Column(db.Numeric, nullable=True)
    ncci_code = db.Column(db.String, nullable=True)
    psd_code = db.Column(db.String, nullable=True)
    psd_rate = db.Column(db.Numeric, nullable=True)
    on_hold = db.Column(db.Boolean, nullable=True)
    exemptions = db.Column(JSONB, nullable=True)
    tax_credit = db.Column(JSONB, nullable=True)
    created_at = db.Column(db.DateTime, nullable=True)
    updated_at = db.Column(db.DateTime, nullable=True)

    employee = db.relationship("Employee", back_populates="taxes_items", lazy="joined")

    def __repr__(self):
        return f"<EmployeeTax {self.id} - {self.tax_code}>"
