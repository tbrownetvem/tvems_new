"""
app/models/aladtec_notes.py
---------------------------
SQLAlchemy model for storing notes tied to Aladtec schedules.
"""

# Standard library imports
from datetime import datetime

# Local application imports
from app.extensions import db


class AladtecNote(db.Model):
    __tablename__ = 'aladtec_notes'

    # Primary key for this table
    id = db.Column(db.Integer, primary_key=True)

    # Matches the schedule_id from AladtecSchedule.schedule_id
    schedule_id = db.Column(db.String(255), nullable=False)

    # Date on which the note applies
    note_date = db.Column(db.Date, nullable=False)

    # Full text of the note
    content = db.Column(db.Text, nullable=False)

    # When this record was created or ingested
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<AladtecNote schedule_id={self.schedule_id} date={self.note_date}>"
