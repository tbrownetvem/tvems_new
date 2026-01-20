# app/models/ops_units.py
"""
SQLAlchemy model for ops.units - Database-driven fleet configuration.

This table replaces hardcoded unit lists in SQL views with a configurable
fleet roster. Each unit can have its own schedule pattern (24h, 12h day, etc.)

Usage:
    from app.models.ops_units import Unit
    
    # Query active 24-hour units
    units_24h = Unit.query.filter_by(is_active=True, schedule_type='24H').all()
    
Migration: After creating this model, run:
    alembic revision --autogenerate -m "add_ops_units_table"
    alembic upgrade head
"""

from datetime import time
from sqlalchemy import Column, Integer, String, Text, Boolean, Time, Index, CheckConstraint
from sqlalchemy.dialects.postgresql import TIMESTAMP
from sqlalchemy.sql import func

from app.extensions import db


class Unit(db.Model):
    """
    Fleet unit configuration table.
    
    Defines which units exist, their schedule patterns, and operating hours.
    Used by unit_operating_windows view to dynamically generate schedules
    instead of hardcoding unit lists.
    
    Schedule Types:
    - 24H: 24-hour shift (midnight to midnight)
    - 12H_DAY: 12-hour day shift (configurable start/end)
    - 12H_NIGHT: 12-hour night shift (configurable start/end)
    - CUSTOM: Custom hours defined by shift_start/shift_end
    """
    __tablename__ = 'units'
    __table_args__ = (
        Index('idx_units_active', 'is_active'),
        Index('idx_units_schedule_type', 'schedule_type'),
        Index('idx_units_call_sign', 'call_sign'),
        CheckConstraint(
            "schedule_type IN ('24H', '12H_DAY', '12H_NIGHT', 'CUSTOM')",
            name='ck_schedule_type'
        ),
        {'schema': 'ops'}
    )
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    
    # Unit identification
    call_sign = Column(String(20), nullable=False, unique=True,
                      comment='Unit identifier (e.g., P311, P321, P371)')
    unit_name = Column(String(100), nullable=True,
                      comment='Descriptive name (e.g., Medic 311)')
    unit_type = Column(String(50), nullable=True,
                      comment='Type: ambulance, medic, supervisor, etc.')
    
    # Station assignment
    station_id = Column(String(20), nullable=True,
                       comment='Home station identifier')
    station_name = Column(String(100), nullable=True,
                         comment='Home station name')
    
    # Schedule configuration
    schedule_type = Column(String(20), nullable=False, default='24H',
                          comment='24H, 12H_DAY, 12H_NIGHT, CUSTOM')
    shift_start = Column(Time, nullable=True,
                        comment='Shift start time (for non-24H schedules)')
    shift_end = Column(Time, nullable=True,
                      comment='Shift end time (for non-24H schedules)')
    
    # Status
    is_active = Column(Boolean, nullable=False, default=True,
                      comment='Whether unit is currently in service')
    is_transport = Column(Boolean, nullable=False, default=True,
                         comment='Whether unit handles transports')
    is_als = Column(Boolean, nullable=False, default=True,
                   comment='ALS capable (vs BLS)')
    
    # Notes
    notes = Column(Text, nullable=True)
    
    # Audit
    created_at = Column(TIMESTAMP(timezone=True), nullable=False,
                       server_default=func.now())
    updated_at = Column(TIMESTAMP(timezone=True), nullable=False,
                       server_default=func.now(), onupdate=func.now())
    
    def __repr__(self):
        return f"<Unit {self.call_sign}>"


# =============================================================================
# Seed data SQL for initial fleet configuration
# =============================================================================
SEED_UNITS_SQL = """
-- Seed ops.units with TVEMS fleet configuration
-- Run after Alembic creates the table

INSERT INTO ops.units (call_sign, unit_name, unit_type, schedule_type, shift_start, shift_end, is_active, is_transport, is_als)
VALUES
    -- 24-hour units
    ('P311', 'Medic 311', 'ambulance', '24H', NULL, NULL, TRUE, TRUE, TRUE),
    ('P321', 'Medic 321', 'ambulance', '24H', NULL, NULL, TRUE, TRUE, TRUE),
    ('P331', 'Medic 331', 'ambulance', '24H', NULL, NULL, TRUE, TRUE, TRUE),
    ('P341', 'Medic 341', 'ambulance', '24H', NULL, NULL, TRUE, TRUE, TRUE),
    ('P351', 'Medic 351', 'ambulance', '24H', NULL, NULL, TRUE, TRUE, TRUE),
    ('P361', 'Medic 361', 'ambulance', '24H', NULL, NULL, TRUE, TRUE, TRUE),
    
    -- Peak-time units (partial day coverage)
    ('P371', 'Medic 371', 'ambulance', 'CUSTOM', '09:00:00', '21:00:00', TRUE, TRUE, TRUE),
    ('P381', 'Medic 381', 'ambulance', 'CUSTOM', '12:00:00', '00:00:00', TRUE, TRUE, TRUE),
    
    -- Support units (examples - adjust as needed)
    ('P312', 'Medic 312', 'ambulance', '24H', NULL, NULL, FALSE, TRUE, TRUE),
    ('P322', 'Medic 322', 'ambulance', '24H', NULL, NULL, FALSE, TRUE, TRUE),
    ('CP32', 'Chief 32', 'supervisor', '24H', NULL, NULL, TRUE, FALSE, FALSE),
    ('BC35', 'Battalion Chief 35', 'supervisor', '24H', NULL, NULL, TRUE, FALSE, FALSE)
ON CONFLICT (call_sign) DO UPDATE SET
    unit_name = EXCLUDED.unit_name,
    unit_type = EXCLUDED.unit_type,
    schedule_type = EXCLUDED.schedule_type,
    shift_start = EXCLUDED.shift_start,
    shift_end = EXCLUDED.shift_end,
    is_active = EXCLUDED.is_active,
    is_transport = EXCLUDED.is_transport,
    is_als = EXCLUDED.is_als,
    updated_at = CURRENT_TIMESTAMP;
"""