# app/models/paycor_pay_rate.py

from app.extensions import db
from sqlalchemy import Column, String, DateTime, Numeric, Integer, ForeignKey, Date, Text, Table
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
from datetime import datetime, date

# Association table bridging PaycorPayRate <-> Employee
paycor_pay_rate_employees = db.Table(
    "paycor_pay_rate_employees",
    db.Column("pay_rate_id", String, db.ForeignKey("paycor_pay_rates.id"), primary_key=True),
    db.Column("employee_id", String, db.ForeignKey("employees.id"), primary_key=True)
)


class PaycorPayRate(db.Model):
    """
    Stores a single pay rate from Paycor's /payrates endpoint (which might be shared by multiple employees).
    """
    __tablename__ = "paycor_pay_rates"

    # The Paycor pay-rate GUID can serve as our primary key
    id = Column(String, primary_key=True)

    # Basic fields from Paycor’s JSON:
    effective_start_date = Column(Date, nullable=True)
    effective_end_date = Column(Date, nullable=True)
    sequence_number = Column(Integer, nullable=True)
    pay_rate = Column(Numeric(scale=6), nullable=True)
    annual_pay_rate = Column(Numeric(scale=2), nullable=True)
    description = Column(Text, nullable=True)
    annual_hours = Column(Integer, nullable=True)
    type = Column(String, nullable=True)  # "Salary" | "Hourly" | "Unpaid"
    reason = Column(String, nullable=True)
    notes = Column(Text, nullable=True)

    # Optionally store the entire "employees" JSON from the Paycor response
    employees_resource = Column(JSONB, nullable=True)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Many-to-Many relationship to Employee
    employees = relationship(
        "Employee",
        secondary=paycor_pay_rate_employees,
        back_populates="pay_rates"
    )

    def __repr__(self):
        return f"<PaycorPayRate id={self.id}>"

    def is_active(self, as_of_date=None):
        """
        Returns True if this pay rate is "active" on a given date.
        Conditions:
          - effective_start_date <= as_of_date
          - effective_end_date is None OR >= as_of_date
        If as_of_date is None, defaults to today's date.
        """
        if as_of_date is None:
            as_of_date = date.today()

        # If no start date, consider it not active (or treat as started infinitely in the past if desired)
        if not self.effective_start_date:
            return False

        if self.effective_start_date > as_of_date:
            return False

        # If there's an end date, it must be >= as_of_date
        if self.effective_end_date and self.effective_end_date < as_of_date:
            return False

        return True

    @property
    def is_current_rate(self):
        """
        Returns True if rate is active 'today' (no end date or end date in the future).
        """
        return self.is_active()

    @property
    def is_historical(self):
        """
        Returns True if effective_end_date is in the past (meaning it ended before today).
        """
        if self.effective_end_date:
            return self.effective_end_date < date.today()
        return False
