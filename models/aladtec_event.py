# app/models/aladtec_event.py

"""
app/models/aladtec_event.py
---------------------------
SQLAlchemy model for a single Aladtec event on a particular date.
Supports creating instances from raw JSON via the from_json() helper.
"""

# Standard library
from datetime import datetime

# Third-party imports
from sqlalchemy.dialects.postgresql import JSONB

# Local application imports
from app.extensions import db


class AladtecEvent(db.Model):
    __tablename__ = "aladtec_events"

    # Auto-increment PK
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)

    # The date key from the API (e.g. "2018-01-16"), stored as a date
    date = db.Column(db.Date, nullable=False)

    # The API’s event identifier
    event_id = db.Column(db.Integer, nullable=False)

    # Optional metadata
    title = db.Column(db.String, nullable=True)
    description = db.Column(db.String, nullable=True)
    location = db.Column(db.String, nullable=True)

    # Start and stop as full DateTime
    start_datetime = db.Column(db.DateTime, nullable=False)
    stop_datetime  = db.Column(db.DateTime, nullable=False)

    # Original timestamp strings (if present)
    start_timestamp = db.Column(db.String, nullable=True)
    stop_timestamp  = db.Column(db.String, nullable=True)

    # Flags indicating if the event bleeds into adjacent days
    extends_before = db.Column(db.Boolean, default=False)
    extends_after  = db.Column(db.Boolean, default=False)

    # List of schedule IDs referencing this event; stored as JSONB
    schedules = db.Column(JSONB, nullable=True)

    # Public visibility flag
    public = db.Column(db.Boolean, default=False)

    def __repr__(self):
        return f"<AladtecEvent id={self.id} event_id={self.event_id} date={self.date}>"

    @classmethod
    def from_json(cls, date_str: str, event_data: dict):
        """
        Build an AladtecEvent from:
          - date_str: the ‘YYYY-MM-DD’ key
          - event_data: dict with keys matching this model’s columns

        Parses ISO strings into Python datetime/date.
        """
        # Parse date key
        parsed_date = datetime.strptime(date_str, "%Y-%m-%d").date()

        # Parse start/stop datetimes from "YYYY-MM-DDTHH:MM"
        start_dt = datetime.fromisoformat(event_data["start_datetime"])
        stop_dt  = datetime.fromisoformat(event_data["stop_datetime"])

        return cls(
            date=parsed_date,
            event_id=event_data["event_id"],
            title=event_data.get("title"),
            description=event_data.get("description"),
            location=event_data.get("location"),
            start_datetime=start_dt,
            stop_datetime=stop_dt,
            start_timestamp=event_data.get("start_timestamp"),
            stop_timestamp=event_data.get("stop_timestamp"),
            extends_before=event_data.get("extends_before", False),
            extends_after=event_data.get("extends_after", False),
            schedules=event_data.get("schedules", []),
            public=event_data.get("public", False),
        )
