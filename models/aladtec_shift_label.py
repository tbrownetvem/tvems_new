"""
app/models/aladtec_shift_label.py
---------------------------------
SQLAlchemy model for daily shift labels imported from Aladtec.
Each record ties a calendar date to a label (e.g., "Black", "Gold").
"""

# Standard library imports
from datetime import datetime

# SQLAlchemy imports
from sqlalchemy import Column, Integer, String, Date, DateTime

# Local application imports
from app.extensions import db


class AladtecShiftLabel(db.Model):
    __tablename__ = "aladtec_shift_labels"

    # Auto-incrementing primary key
    id = Column(Integer, primary_key=True, autoincrement=True)

    # The calendar date for this label (YYYY-MM-DD)
    date = Column(Date, nullable=False)

    # The label assigned by Aladtec for that date (may be null)
    label = Column(String(255), nullable=True)

    # Record creation timestamp
    created_at = Column(DateTime, default=datetime.utcnow)
    # Record last-update timestamp
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<AladtecShiftLabel id={self.id} date={self.date} label={self.label}>"

    @classmethod
    def from_dict(cls, label_data: dict):
        """
        Construct an AladtecShiftLabel from a dict:
            { 'date': 'YYYY-MM-DD', 'label': 'Black' }

        Raises:
            ValueError: if 'date' is missing or invalid.
        """
        date_str = label_data.get('date')
        if not date_str:
            raise ValueError("Missing 'date' for AladtecShiftLabel")

        # Parse the date string into a datetime.date
        parsed_date = datetime.strptime(date_str, "%Y-%m-%d").date()
        return cls(date=parsed_date, label=label_data.get('label'))
