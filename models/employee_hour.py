from __future__ import annotations

from sqlalchemy import String, DateTime, Numeric, Text, Index
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
from app.extensions import db


class EmployeeHour(db.Model):
    __tablename__ = "employee_hours"

    # Columns (match your existing schema)
    id = db.Column(String(64), primary_key=True)
    employee_id = db.Column(
        String(64),
        db.ForeignKey("employees.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    legal_entity_earning_id = db.Column(String(64))
    department_id = db.Column(String(64))
    start_datetime = db.Column(DateTime(timezone=True), nullable=False)
    total = db.Column(Numeric(10, 2), nullable=False)
    note = db.Column(Text)
    activity_type_id = db.Column(String(64))
    hour_ref_id = db.Column(String(64), index=True)
    labor_codes = db.Column(JSONB)
    work_location_id = db.Column(String(64))
    created_at = db.Column(DateTime(timezone=True), server_default=db.text("now()"))
    updated_at = db.Column(DateTime(timezone=True), server_default=db.text("now()"))

    # Relationship back to Employee
    employee = relationship(
        "Employee",
        back_populates="hours",
        primaryjoin="EmployeeHour.employee_id == Employee.id",
        foreign_keys=[employee_id],
    )

    # Helpful composite index from your historical schema
    __table_args__ = (
        Index("ix_employee_hours_employee_id_start", "employee_id", "start_datetime"),
    )

    def __repr__(self) -> str:
        return f"<EmployeeHour id={self.id!r} employee_id={self.employee_id!r} start={self.start_datetime}>"
