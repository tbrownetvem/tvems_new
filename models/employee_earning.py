# app/models/employee_earning.py
from __future__ import annotations

from sqlalchemy import String, Boolean, Integer, DateTime
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
from app.extensions import db  # unified to the same SQLAlchemy() instance

class EmployeeEarning(db.Model):
    __tablename__ = "employee_earnings"

    id = db.Column(String, primary_key=True)
    employee_id = db.Column(
        String,
        db.ForeignKey("employees.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    code = db.Column(String)
    description = db.Column(String)
    type = db.Column(String)
    frequency = db.Column(String)
    sequence_number = db.Column(Integer)
    include_in_pay = db.Column(String)
    on_hold = db.Column(Boolean)
    effective_start_date = db.Column(DateTime(timezone=False))
    effective_end_date = db.Column(DateTime(timezone=False))
    legal_entity_earning_id = db.Column(String)
    amount_data = db.Column(JSONB)

    # ↔ Employees
    employee = relationship(
        "Employee",
        back_populates="earnings",
        primaryjoin="EmployeeEarning.employee_id == Employee.id",
        foreign_keys=[employee_id],
    )

    # ↔ Earning amounts (this was missing)
    amounts = relationship(
        "EarningAmount",
        back_populates="earning",
        cascade="all, delete-orphan",
        passive_deletes=True,
        primaryjoin="EarningAmount.earning_id == EmployeeEarning.id",
        foreign_keys="EarningAmount.earning_id",
    )

    def __repr__(self) -> str:
        return f"<EmployeeEarning id={self.id!r} employee_id={self.employee_id!r}>"
