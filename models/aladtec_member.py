# app/models/aladtec_member.py

"""
app/models/aladtec_member.py
----------------------------
SQLAlchemy model for a directory of Aladtec members.
Links (optionally) back to your Employee table via employee_id FK.
"""

# Standard library
from datetime import datetime

# Local application imports
from app.extensions import db


class AladtecMember(db.Model):
    __tablename__ = 'aladtec_members'

    # PK for this table
    id = db.Column(db.Integer, primary_key=True)

    # Aladtec’s unique numeric member ID
    member_id = db.Column(db.Integer, unique=True, nullable=False)

    is_active = db.Column(db.Boolean, default=True, nullable=False)
    formatted_name = db.Column(db.String(255))
    first_name = db.Column(db.String(255))
    last_name = db.Column(db.String(255))
    login = db.Column(db.String(255))
    mobile_phone = db.Column(db.String(50))
    primary_email = db.Column(db.String(255))
    secondary_emails = db.Column(db.JSON)  # list of emails

    # Hire date from Aladtec, converted to a date
    date_hired = db.Column(db.Date)

    # Various IDs stored as JSON arrays
    schedule_ids = db.Column(db.JSON)
    position_qualification_ids = db.Column(db.JSON)
    custom_attributes = db.Column(db.JSON)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Optional link to your Employee record (if one exists)
    employee_id = db.Column(db.String, db.ForeignKey("employees.id"), unique=True, nullable=True)
    employee = db.relationship("Employee", back_populates="aladtec_member")

    def __repr__(self):
        return f"<AladtecMember {self.member_id}: {self.formatted_name}>"
