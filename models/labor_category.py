# app/models/labor_category.py
from app.extensions import db
from sqlalchemy import Column, String, Integer


class LaborCategory(db.Model):
    __tablename__ = "labor_categories"

    # Primary key for the labor category.
    labor_category_id = Column(String, primary_key=True)
    legal_entity_id = Column(String, nullable=False)
    labor_category_name = Column(String, nullable=True)
    category_level = Column(Integer, nullable=True)
    category_item_count = Column(Integer, nullable=True)

    def __repr__(self):
        return f"<LaborCategory {self.labor_category_name}>"
