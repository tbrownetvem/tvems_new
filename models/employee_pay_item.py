# app/models/employee_pay_item.py
from __future__ import annotations

from sqlalchemy.dialects.postgresql import JSONB
from app.extensions import db


class EmployeePayItem(db.Model):
    __tablename__ = "employee_pay_items"

    id = db.Column(db.String, primary_key=True)
    employee_id = db.Column(db.String, db.ForeignKey("employees.id", ondelete="CASCADE"), index=True, nullable=False)

    pay_item_code = db.Column(db.String, nullable=True)
    description = db.Column(db.String, nullable=True)
    type = db.Column(db.String, nullable=True)
    effective_start_date = db.Column(db.DateTime, nullable=True)
    effective_end_date = db.Column(db.DateTime, nullable=True)
    meta = db.Column(JSONB, nullable=True)

    # FIXED: Removed back_populates="pay_items" because Employee.pay_items was removed
    # to prevent mapper corruption. This is now a one-way relationship.
    employee = db.relationship("Employee", lazy="joined")