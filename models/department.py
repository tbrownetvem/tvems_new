"""
app/models/department.py
------------------------
SQLAlchemy model for organizational departments imported from Paycor.
Tracks hierarchy (parent_id), payroll mappings, and optional location info.
"""

# Standard library imports
from datetime import datetime

# Local application import
from app.extensions import db


class Department(db.Model):
    __tablename__ = "departments"

    # Paycor uses GUIDs as string IDs for departments
    id = db.Column(db.String, primary_key=True)

    # Your own department code (if provided)
    code = db.Column(db.String, nullable=True)

    # Human-readable department name/description
    description = db.Column(db.String, nullable=True)

    # Parent department ID for hierarchical structures
    parent_id = db.Column(db.String, nullable=True)

    # Depth in the hierarchy (e.g., 1=root, 2=sub-dept, etc.)
    level = db.Column(db.Integer, nullable=False)

    # Optional mapping to your payroll system’s department ID
    payroll_id = db.Column(db.String, nullable=True)
    payroll_description = db.Column(db.String, nullable=True)

    # If departments are tied to specific work locations
    work_location_id = db.Column(db.String, nullable=True)
    work_location_name = db.Column(db.String, nullable=True)

    # Audit fields
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False
    )

    def __repr__(self):
        """
        Show a concise summary for debugging.
        """
        return f"<Department id={self.id} description={self.description}>"

    def to_dict(self):
        """
        Serialize all columns to a dict, for JSON output or blueprint generation.
        """
        return {
            column.name: getattr(self, column.name)
            for column in self.__table__.columns
        }
