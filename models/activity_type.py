# app/models/activity_type.py

from sqlalchemy import Column, String, Boolean
from app.extensions import db


class ActivityType(db.Model):
    __tablename__ = "activity_types"

    id = Column(String, primary_key=True)  # Paycor GUID for activity type
    name = Column(String, nullable=True)
    color = Column(String, nullable=True)
    type = Column(String, nullable=True)  # Expected values: "Productive" or "NonProductive"
    is_custom = Column(Boolean, default=False)

    def __repr__(self):
        return f"<ActivityType {self.id} - {self.name}>"

    def to_dict(self):
        return {column.name: getattr(self, column.name) for column in self.__table__.columns}
