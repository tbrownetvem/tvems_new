"""
app/models/aladtec_schedule_definition.py
-----------------------------------------
SQLAlchemy models for storing Aladtec schedule and position definitions.

These lookup tables map numeric IDs to human-readable names:
- schedule_id → schedule_name (e.g., 21 → "Battalion Chief (BC35)")
- position_id → position_label (e.g., 56 → "Battalion Chief")

The /schedules endpoint returns this mapping, which is then used to
populate activity_type_name and related fields in aladtec_schedules.
"""

from datetime import datetime

from sqlalchemy import Column, Integer, String, Boolean, DateTime, Index, UniqueConstraint, text
from sqlalchemy.dialects.postgresql import JSONB

from app.extensions import db


class AladtecScheduleDefinition(db.Model):
    """
    Stores schedule definitions from Aladtec /schedules endpoint.

    Maps schedule_id to schedule_name (e.g., "Ambulance 1", "Battalion Chief (BC35)").
    Also stores the positions array for each schedule.
    """
    __tablename__ = 'aladtec_schedule_definitions'
    __table_args__ = (
        Index('ix_aladtec_sched_def_schedule_id', 'schedule_id'),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)

    # Aladtec schedule_id (unique identifier from /schedules)
    schedule_id = Column(Integer, nullable=False, unique=True,
                         comment='Aladtec schedule_id from /schedules endpoint')

    # Human-readable schedule name
    schedule_name = Column(String(255), nullable=False,
                           comment='Human-readable schedule name (e.g., "Ambulance 1")')

    # Schedule status
    is_archived = Column(Boolean, default=False)
    sort_order = Column(Integer, comment='Display order from Aladtec setup')

    # Full positions array as JSONB for flexibility
    # Each position has: position_id, position_qualification_id, label, order
    positions = Column(JSONB, comment='Array of position definitions')

    # Audit timestamps
    created_at = Column(DateTime(timezone=True), server_default=text('NOW()'))
    updated_at = Column(DateTime(timezone=True), server_default=text('NOW()'),
                        onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<AladtecScheduleDefinition {self.schedule_id}: {self.schedule_name}>"

    def get_position_label(self, position_id: int) -> str:
        """
        Get the position label for a given position_id.

        Args:
            position_id: The Aladtec position_id

        Returns:
            Position label string, or empty string if not found
        """
        if not self.positions:
            return ""
        for pos in self.positions:
            if pos.get('position_id') == position_id:
                return pos.get('label', '')
        return ""


class AladtecPositionDefinition(db.Model):
    """
    Denormalized position lookup table.

    Maps (schedule_id, position_id) to position_label.
    This provides faster lookups than parsing the JSONB positions array.
    """
    __tablename__ = 'aladtec_position_definitions'
    __table_args__ = (
        UniqueConstraint('position_id', 'schedule_id', name='uq_aladtec_pos_def_pos_sched'),
        Index('ix_aladtec_pos_def_position_id', 'position_id'),
        Index('ix_aladtec_pos_def_schedule_id', 'schedule_id'),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)

    # Position identifier (unique per schedule)
    position_id = Column(Integer, nullable=False,
                         comment='Aladtec position_id')

    # Parent schedule
    schedule_id = Column(Integer, nullable=False,
                         comment='Parent schedule_id')

    # Human-readable position label
    position_label = Column(String(255), nullable=False,
                            comment='Position label (e.g., "Driver", "EMT", "Captain")')

    # Position qualification type
    position_qualification_id = Column(Integer,
                                       comment='Position qualification type ID')

    # Display order
    sort_order = Column(Integer)

    # Audit timestamps
    created_at = Column(DateTime(timezone=True), server_default=text('NOW()'))
    updated_at = Column(DateTime(timezone=True), server_default=text('NOW()'),
                        onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<AladtecPositionDefinition {self.schedule_id}/{self.position_id}: {self.position_label}>"