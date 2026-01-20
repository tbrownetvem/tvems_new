from sqlalchemy import Column, String, DateTime
from app.extensions import db
from datetime import datetime

class SchedulingJob(db.Model):
    __tablename__ = "scheduling_jobs"

    scheduling_job_id = Column(String, primary_key=True)  # Unique identifier from Paycor
    scheduling_job_name = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<SchedulingJob {self.scheduling_job_id} - {self.scheduling_job_name}>"

    def to_dict(self):
        return {column.name: getattr(self, column.name) for column in self.__table__.columns}
