from sqlalchemy import Column, String, Integer, DateTime
from app.extensions import db
from datetime import datetime

class LaborCode(db.Model):
    __tablename__ = "labor_codes"

    # Labor Code ID from Paycor
    id = Column(String, primary_key=True)  # corresponds to laborCodeId
    labor_category_id = Column(String, nullable=False)  # laborCategoryId
    legal_entity_id = Column(Integer, nullable=False)
    labor_code_name = Column(String, nullable=True)
    description = Column(String, nullable=True)
    code = Column(String, nullable=True)
    effective_start_date = Column(DateTime, nullable=True)
    effective_end_date = Column(DateTime, nullable=True)

    def __repr__(self):
        return f"<LaborCode {self.id} - {self.labor_code_name}>"

    def to_dict(self):
        return {column.name: getattr(self, column.name) for column in self.__table__.columns}
