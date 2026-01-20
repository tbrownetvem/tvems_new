from sqlalchemy import Column, String, Boolean, DateTime
from app.extensions import db
from datetime import datetime

class ScheduleGroup(db.Model):
    __tablename__ = "schedule_groups"

    id = Column(String, primary_key=True)  # Schedule Group identifier from Paycor
    name = Column(String, nullable=True)
    is_active = Column(Boolean, default=True)  # Whether the schedule group is active
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<ScheduleGroup {self.id} - {self.name}>"

    def to_dict(self):
        return {column.name: getattr(self, column.name) for column in self.__table__.columns}
