from __future__ import annotations

from sqlalchemy import String, Boolean, Integer, DateTime
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
from app.extensions import db


class EmployeeDeduction(db.Model):
    __tablename__ = "employee_deductions"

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
    legal_entity_deduction_id = db.Column(String)
    amount_data = db.Column(JSONB)

    employee = relationship(
        "Employee",
        back_populates="deductions",
        primaryjoin="EmployeeDeduction.employee_id == Employee.id",
        foreign_keys=[employee_id],
    )

    def __repr__(self) -> str:
        return f"<EmployeeDeduction id={self.id!r} employee_id={self.employee_id!r}>"
