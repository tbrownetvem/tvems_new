# app/models/general_ledger.py - FIXED: Use back_populates instead of backref

from sqlalchemy import Column, String, Integer, Numeric, ForeignKey, Index
from sqlalchemy.orm import relationship
from app.extensions import db

class GeneralLedger(db.Model):
    __tablename__ = "general_ledger"
    __table_args__ = (
        Index("ix_general_ledger_planner_id", "planner_id"),
        Index("ix_general_ledger_employee_id", "employee_id"),
        Index("ix_general_ledger_department_id", "department_id"),
        Index("ix_general_ledger_account_number", "account_number"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    planner_id = Column(String, nullable=True)
    employee_id = Column(String, ForeignKey("employees.id"), nullable=True)
    first_name = Column(String, nullable=True)
    last_name = Column(String, nullable=True)
    middle_name = Column(String, nullable=True)
    department_id = Column(String, nullable=True)
    department_description = Column(String, nullable=True)
    department_code = Column(Integer, nullable=True)
    debit_amount = Column(Numeric, nullable=True)
    account_description = Column(String, nullable=True)
    account_number = Column(String, nullable=True)
    account_itemize = Column(String, nullable=True)
    credit_amount = Column(Numeric, nullable=True)
    item_description = Column(String, nullable=True)

    # FIXED: Use back_populates instead of backref to prevent mapper corruption
    employee = relationship("Employee", back_populates="general_ledgers")

    def __repr__(self):
        return f"<GeneralLedger id={self.id} employee_id={self.employee_id} planner_id={self.planner_id}>"

    def to_dict(self):
        """Convert the record to a dictionary."""
        return {column.name: getattr(self, column.name) for column in self.__table__.columns}