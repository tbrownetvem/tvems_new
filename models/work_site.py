from sqlalchemy import Column, String, DateTime
from app.extensions import db
from datetime import datetime

class WorkSite(db.Model):
    __tablename__ = "work_sites"

    id = Column(String, primary_key=True)  # Work Site identifier from Paycor
    name = Column(String, nullable=True)
    street_line1 = Column(String, nullable=True)
    street_line2 = Column(String, nullable=True)
    city = Column(String, nullable=True)
    state = Column(String, nullable=True)
    zip_code = Column(String, nullable=True)
    country = Column(String, nullable=True)
    phone_number = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<WorkSite {self.id} - {self.name}>"

    def to_dict(self):
        return {column.name: getattr(self, column.name) for column in self.__table__.columns}
