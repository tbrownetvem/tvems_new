"""
app/models/aladtec_schedule.py - ENHANCED
-----------------------------------------
SQLAlchemy model for storing schedule entries imported from Aladtec.
Includes indexes for performance and a uniqueness constraint to prevent
duplicate entries for the same schedule_id + time window.

CRITICAL FIX: Changed from backref to back_populates to prevent mapper corruption.

ENHANCED (2026-01-20):
- Added position_id column for lookup to position definitions
- The /scheduled-time endpoint returns numeric IDs which are resolved via
  aladtec_schedule_definitions and aladtec_position_definitions lookup tables
"""

# Standard library imports
from datetime import datetime

# SQLAlchemy imports
from sqlalchemy import (
    Column, String, DateTime, Text, Numeric,
    ForeignKey, Index, UniqueConstraint
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship

# Local application import
from app.extensions import db


class AladtecSchedule(db.Model):
    __tablename__ = 'aladtec_schedules'
    __table_args__ = (
        # Indexes to speed up common queries
        Index("ix_aladtec_schedule_member_id", "member_id"),
        Index("ix_aladtec_schedule_start_datetime", "start_datetime"),
        Index("ix_aladtec_schedule_end_datetime", "end_datetime"),
        Index("ix_aladtec_schedule_work_site_id", "work_site_id"),
        Index("ix_aladtec_schedule_work_location_id", "work_location_id"),
        Index("ix_aladtec_schedule_activity_type_id", "activity_type_id"),
        Index("ix_aladtec_schedule_source", "source"),
        Index("ix_aladtec_schedule_position_id", "position_id"),  # NEW
        # Prevent duplicate schedule entries for the same member and time window
        # Changed to include member_id for proper uniqueness
        UniqueConstraint(
            'schedule_id', 'member_id', 'start_datetime', 'end_datetime',
            name='uq_aladtec_schedule_instance'
        ),
    )

    # Primary key
    id = Column(db.Integer, primary_key=True)

    # Unique identifiers from Aladtec
    schedule_id = Column(String(255), nullable=False)  # Aladtec's schedule template ID
    member_id   = Column(String(255), nullable=False)  # Aladtec's member ID

    # ═══════════════════════════════════════════════════════════════════════
    # ENHANCED: Position ID for lookup (2026-01-20)
    # The /scheduled-time endpoint returns position_id as a numeric ID.
    # This joins to aladtec_position_definitions to get the position label.
    # ═══════════════════════════════════════════════════════════════════════
    position_id = Column(String(50), nullable=True)  # Aladtec's position_id for lookup

    # Optional link to your local Employee record
    employee_id = Column(String(255), ForeignKey("employees.id"), nullable=True)

    # Scheduled start and end timestamps
    start_datetime = Column(DateTime, nullable=False)
    end_datetime   = Column(DateTime, nullable=False)

    # Free-text notes and location names
    notes           = Column(Text, nullable=True)
    work_location   = Column(String(255), nullable=True)

    # Raw labor codes assigned to this shift (stored as JSON array)
    labor_codes     = Column(JSONB, nullable=True)

    # Audit timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Additional site/location metadata for easier querying
    work_site_id       = Column(String, nullable=True)
    work_site_name     = Column(String, nullable=True)
    work_location_id   = Column(String, nullable=True)
    work_location_name = Column(String, nullable=True)

    # Miscellaneous numeric/text fields from Aladtec
    distance               = Column(Numeric, nullable=True)
    acknowledgement_status = Column(String, nullable=True)
    activity_type_id       = Column(String, nullable=True)
    activity_type_name     = Column(String, nullable=True)  # Populated from /schedules lookup
    activity_type_color    = Column(String, nullable=True)
    source                 = Column(String, nullable=True)

    # FIXED: Use back_populates instead of backref to prevent mapper corruption
    employee = relationship(
        "Employee",
        back_populates="aladtec_schedules",
        foreign_keys=[employee_id]
    )

    def __repr__(self):
        return (
            f"<AladtecSchedule "
            f"schedule_id={self.schedule_id} "
            f"member_id={self.member_id} "
            f"position={self.activity_type_name} "
            f"employee_id={self.employee_id}>"
        )

    def to_dict(self):
        """
        Serialize all columns into a dict.
        Useful for JSON responses or automated blueprints.
        """
        return {
            col.name: getattr(self, col.name)
            for col in self.__table__.columns
        }