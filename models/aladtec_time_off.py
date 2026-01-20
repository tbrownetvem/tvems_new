"""
app/models/aladtec_time_off.py
------------------------------
SQLAlchemy model for time-off requests imported from Aladtec.
Each record represents a single approved or pending time-off interval.
"""

# Standard library imports
from datetime import datetime

# SQLAlchemy imports
from sqlalchemy import Column, String, Boolean, DateTime

# Local application import
from app.extensions import db


class AladtecTimeOff(db.Model):
    __tablename__ = 'aladtec_time_off'

    # Primary key for this table
    id = Column(db.Integer, primary_key=True)

    # Aladtec’s member identifier (ties back to AladtecMember.member_id)
    member_id = Column(String(255), nullable=False)

    # Start and end datetimes of the time-off request
    start_datetime = Column(DateTime, nullable=False)
    end_datetime   = Column(DateTime, nullable=False)

    # Reason text provided by Aladtec
    reason = Column(String(255), nullable=True)

    # Whether the time-off has been approved
    approved = Column(Boolean, default=False, nullable=False)

    # Timestamp when this record was created in our DB
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    def __repr__(self):
        return (
            f"<AladtecTimeOff member_id={self.member_id} "
            f"from={self.start_datetime.isoformat()} "
            f"to={self.end_datetime.isoformat()}>"
        )

    def to_dict(self):
        """
        Serialize this record to a dict for JSON output or blueprint generation.
        """
        return {
            col.name: getattr(self, col.name)
            for col in self.__table__.columns
        }
