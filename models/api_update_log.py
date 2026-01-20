"""
app/models/api_update_log.py
----------------------------
SQLAlchemy model to record metadata and outcomes of each API update task.
Tracks start/end dates, record counts, duration, and any errors for auditing
and data quality monitoring.
"""

# Standard library imports
from datetime import datetime, date

# Local application import
from app.extensions import db


class ApiUpdateLog(db.Model):
    __tablename__ = "api_update_logs"

    # Auto-incrementing primary key
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)

    # Logical label for the update task (e.g., 'employee_info', 'schedules')
    update_type = db.Column(db.String(100), nullable=False)

    # The API endpoint or descriptive identifier used for this run
    endpoint = db.Column(db.String(255), nullable=False)

    # Outcome status: 'success' or 'failure'
    status = db.Column(db.String(50), nullable=False)

    # Timestamp when the update finished (or last logged)
    update_time = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    # Optional parameters used to filter the API call
    start_date = db.Column(db.Date, nullable=True)
    end_date   = db.Column(db.Date, nullable=True)

    # Counts of records affected during this run
    records_created = db.Column(db.Integer, default=0, nullable=True)
    records_updated = db.Column(db.Integer, default=0, nullable=True)
    records_deleted = db.Column(db.Integer, default=0, nullable=True)

    # Total volume of data processed (e.g., number of JSON objects)
    data_volume = db.Column(db.Integer, default=0, nullable=True)

    # Detailed error message on failure, or null on success
    error_message = db.Column(db.Text, nullable=True)

    # Identifier for the background task (e.g., Celery task ID)
    task_id = db.Column(db.String(100), nullable=True)

    # Duration of the API update in seconds
    duration = db.Column(db.Float, nullable=True)

    # Free-text notes or additional context
    notes = db.Column(db.Text, nullable=True)

    def __repr__(self):
        """
        Return a concise summary of this log entry.
        """
        return (
            f"<ApiUpdateLog id={self.id} "
            f"type={self.update_type} "
            f"status={self.status} "
            f"at={self.update_time.isoformat()}>"
        )

    def to_dict(self):
        """
        Serialize all columns into a dict. Useful for JSON responses
        and automated blueprint documentation.
        """
        return {
            column.name: getattr(self, column.name)
            for column in self.__table__.columns
        }
