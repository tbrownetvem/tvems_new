from sqlalchemy import Column, String, Integer, Boolean
from sqlalchemy.dialects.postgresql import JSONB
from app.extensions import db

class JobTitle(db.Model):
    __tablename__ = "job_titles"

    # Job Title ID from Paycor (jobTitleId)
    id = Column(String, primary_key=True)
    job_title = Column(String, nullable=True)      # jobTitle
    job_code = Column(String, nullable=True)         # jobCode
    job_category = Column(Integer, nullable=True)    # jobCategory
    is_archived = Column(Boolean, default=False)     # isArchived
    # Store the tenant information as JSONB (resource reference)
    tenant = Column(JSONB, nullable=True)

    def __repr__(self):
        return f"<JobTitle {self.id} - {self.job_title}>"

    def to_dict(self):
        """Convert the job title record to a dictionary."""
        return {column.name: getattr(self, column.name) for column in self.__table__.columns}
