# app/models/employee_schedule.py
"""
EmployeeSchedule model - unified schedule table.

CRITICAL:
- Uses composite primary key (source, source_id)
- Uses start_datetime/end_datetime (NOT start_utc/end_utc) to match database schema
"""
from __future__ import annotations
from sqlalchemy import Index, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
from app.extensions import db


class EmployeeSchedule(db.Model):
    """
    Unified employee schedule table.

    Merges schedules from multiple sources (Paycor, Aladtec) into a single table.
    Uses composite primary key (source, source_id) to uniquely identify each schedule entry.

    SCHEMA NOTES:
    - Composite PK: (source, source_id) - NO single 'id' column
    - Time columns: start_datetime, end_datetime (NOT start_utc, end_utc)
    - This matches the 20251222_01 migration that standardized column names
    """
    __tablename__ = "employee_schedules"

    # ═══════════════════════════════════════════════════════════════════
    # Composite Primary Key (source, source_id)
    # ═══════════════════════════════════════════════════════════════════

    source = db.Column(
        db.String(32),
        nullable=False,
        primary_key=True,  # Part 1 of composite PK
        comment="Source system: 'paycor' or 'aladtec'"
    )

    source_id = db.Column(
        db.String(128),
        nullable=False,
        primary_key=True,  # Part 2 of composite PK
        comment="ID from the source system"
    )

    # ─────────────── Employee Reference ───────────────
    employee_id = db.Column(
        db.String(36),
        db.ForeignKey("employees.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
        comment="Foreign key to employees table (nullable if no mapping)"
    )

    # ═══════════════════════════════════════════════════════════════════
    # CRITICAL: Column names are start_datetime/end_datetime
    # (Migration 20251222_01 changed from start_utc/end_utc to start_datetime/end_datetime)
    # ═══════════════════════════════════════════════════════════════════

    start_datetime = db.Column(
        db.DateTime(timezone=True),
        index=True,
        nullable=False,
        comment="Schedule start time (timezone-aware)"
    )

    end_datetime = db.Column(
        db.DateTime(timezone=True),
        index=True,
        nullable=False,
        comment="Schedule end time (timezone-aware)"
    )

    # ─────────────── Schedule Details ───────────────
    title = db.Column(
        db.String(255),
        nullable=True,
        comment="Schedule title or description"
    )

    job_id = db.Column(db.String(64), nullable=True)
    job_name = db.Column(db.String(255), nullable=True)

    schedule_group_id = db.Column(db.String(64), nullable=True)
    schedule_group_name = db.Column(db.String(255), nullable=True)

    work_site_id = db.Column(db.String(64), nullable=True)
    work_site_name = db.Column(db.String(255), nullable=True)

    notes = db.Column(
        db.Text,
        nullable=True,
        comment="Free-form notes about the schedule"
    )

    # ─────────────── Raw Data ───────────────
    raw_payload = db.Column(
        JSONB,
        nullable=False,
        server_default=text("'{}'::jsonb"),
        comment="Original data from source system"
    )

    # ─────────────── Audit Timestamps ───────────────
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        server_default=text("now()"),
        comment="When this record was created"
    )

    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        server_default=text("now()"),
        comment="When this record was last updated"
    )

    # ═══════════════════════════════════════════════════════════════════
    # Relationships
    # ═══════════════════════════════════════════════════════════════════

    employee = relationship(
        "Employee",
        back_populates="employee_schedules",
        foreign_keys=[employee_id],
        lazy="joined",
    )

    # ═══════════════════════════════════════════════════════════════════
    # Database Indexes
    # ═══════════════════════════════════════════════════════════════════

    __table_args__ = (
        # Composite index for common query patterns
        Index("ix_emp_sched_emp_start", employee_id, start_datetime),
        Index("ix_emp_sched_source", source),
        Index("ix_emp_sched_dates", start_datetime, end_datetime),
    )

    def __repr__(self) -> str:
        return (
            f"<EmployeeSchedule source={self.source!r} "
            f"source_id={self.source_id!r} "
            f"emp={self.employee_id!r} "
            f"{self.start_datetime}→{self.end_datetime}>"
        )

    @property
    def duration_hours(self) -> float | None:
        """Calculate schedule duration in hours."""
        if self.start_datetime and self.end_datetime:
            delta = self.end_datetime - self.start_datetime
            return delta.total_seconds() / 3600.0
        return None

    # Backwards compatibility properties for any code still referencing old names
    @property
    def start_utc(self):
        """Alias for backwards compatibility - use start_datetime instead."""
        return self.start_datetime

    @property
    def end_utc(self):
        """Alias for backwards compatibility - use end_datetime instead."""
        return self.end_datetime