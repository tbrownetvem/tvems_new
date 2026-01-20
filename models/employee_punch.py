from __future__ import annotations

from sqlalchemy import String, Boolean, Integer, DateTime, Text, Numeric
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
from app.extensions import db


class EmployeePunch(db.Model):
    __tablename__ = "employee_punches"

    id = db.Column(String, primary_key=True)
    employee_id = db.Column(
        String,
        db.ForeignKey("employees.id", ondelete="CASCADE"),
        index=True,
        nullable=True,
    )
    punch_ref_id = db.Column(String)
    punch_status_type = db.Column(String)
    is_transfer = db.Column(Boolean)
    activity_type_id = db.Column(String)
    note = db.Column(Text)
    labor_codes = db.Column(JSONB)
    work_location_id = db.Column(String)
    created_at = db.Column(DateTime(timezone=True))
    updated_at = db.Column(DateTime(timezone=True))
    punch_id = db.Column(String)
    punch_date_time = db.Column(DateTime(timezone=False))
    department_guid = db.Column(String)
    badge_number = db.Column(Integer)
    display_date = db.Column(DateTime(timezone=False))
    punch_in = db.Column(DateTime(timezone=False))
    punch_out = db.Column(DateTime(timezone=False))
    hour_amount = db.Column(Numeric)
    department_code = db.Column(String)
    department_name = db.Column(String)
    earning_code = db.Column(String)
    estimated_gross_pay = db.Column(Numeric)
    employee_number = db.Column(String)

    employee = relationship(
        "Employee",
        back_populates="punches",
        primaryjoin="EmployeePunch.employee_id == Employee.id",
        foreign_keys=[employee_id],
    )

    def __repr__(self) -> str:
        return f"<EmployeePunch id={self.id!r} employee_id={self.employee_id!r}>"
