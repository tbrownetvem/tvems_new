# app/models/paycor_schedule.py
"""
PaycorScheduleShift model - matches scheduling.py service expectations.

CRITICAL: Uses 'id' as primary key (NOT shift_id) and start_utc/end_utc (NOT start_date_time/end_date_time).
This matches what the scheduling.py service creates.

FIX 2026-01-17: Changed employee relationship from lazy="joined" to lazy="select"
to prevent UndefinedColumn errors when Employee model has columns not yet in database.
"""
from __future__ import annotations

from sqlalchemy import Index, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship

from app.extensions import db


class PaycorScheduleShift(db.Model):
    """
    Canonical Paycor scheduling shift; keep this as the single definition.

    Stores shift/schedule data from Paycor Scheduling API endpoint:
    GET /v1/legalentities/{legalEntityId}/schedulingShifts
    """
    __tablename__ = "paycor_schedules"

    # ═══════════════════════════════════════════════════════════════════════
    # CRITICAL: Primary key is 'id' (NOT shift_id)
    # ═══════════════════════════════════════════════════════════════════════
    # The scheduling.py service uses session.get(PaycorScheduleShift, str(sid))
    # which requires the PK to be named 'id'

    id = db.Column(
        db.String(64),
        primary_key=True,
        nullable=False,
        comment="Unique shift identifier from Paycor API (shift GUID)"
    )

    # ─────────────── Employee Reference ───────────────
    employee_id = db.Column(
        db.String(36),
        db.ForeignKey("employees.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
        comment="Foreign key to employees table (via crosswalk mapping)"
    )

    # ═══════════════════════════════════════════════════════════════════════
    # CRITICAL: Time columns are start_utc/end_utc (NOT start_date_time/end_date_time)
    # ═══════════════════════════════════════════════════════════════════════
    # The scheduling.py service sets start_utc=_to_utc(...) and end_utc=_to_utc(...)

    start_utc = db.Column(
        db.DateTime(timezone=True),
        index=True,
        nullable=False,
        comment="Start time of the shift (UTC)"
    )

    end_utc = db.Column(
        db.DateTime(timezone=True),
        index=True,
        nullable=False,
        comment="End time of the shift (UTC)"
    )

    # ─────────────── Shift Details ───────────────
    title = db.Column(
        db.String(255),
        nullable=True,
        comment="Shift title or description"
    )

    # ─────────────── Scheduling Organization ───────────────
    job_id = db.Column(
        db.String(64),
        nullable=True,
        comment="ID of the scheduling job/position"
    )
    job_name = db.Column(db.String(255), nullable=True)

    schedule_group_id = db.Column(
        db.String(64),
        nullable=True,
        comment="ID of the schedule group"
    )
    schedule_group_name = db.Column(db.String(255), nullable=True)

    # ─────────────── Location ───────────────
    work_site_id = db.Column(
        db.String(64),
        nullable=True,
        comment="Paycor work site ID"
    )
    work_site_name = db.Column(db.String(255), nullable=True)

    # ─────────────── Notes ───────────────
    notes = db.Column(
        db.Text,
        nullable=True,
        comment="Free-form notes about the shift"
    )

    # ─────────────── Raw Data ───────────────
    raw_payload = db.Column(
        JSONB,
        nullable=False,
        server_default=text("'{}'::jsonb"),
        comment="Original JSON data from Paycor API"
    )

    # ═══════════════════════════════════════════════════════════════════════
    # Relationships
    # ═══════════════════════════════════════════════════════════════════════
    #
    # FIX: Changed from lazy="joined" to lazy="select"
    #
    # Why this matters:
    # - lazy="joined" generates: SELECT paycor_schedules.*, employees.* FROM ...
    # - This fails if Employee model has columns not in the database
    # - lazy="select" only loads Employee when explicitly accessed
    # - This prevents UndefinedColumn errors during initial queries
    #
    # Performance note: This adds N+1 queries if you iterate shifts and access
    # employee properties. If you need batch employee loading, use:
    #   query.options(joinedload(PaycorScheduleShift.employee))
    # ═══════════════════════════════════════════════════════════════════════

    employee = relationship(
        "Employee",
        back_populates="paycor_schedules",
        lazy="select",  # FIX: was "joined" - caused UndefinedColumn errors
        foreign_keys=[employee_id],
    )

    # ═══════════════════════════════════════════════════════════════════════
    # Database Indexes
    # ═══════════════════════════════════════════════════════════════════════

    __table_args__ = (
        # Composite index for common query pattern
        Index("ix_paycor_shift_emp_start", employee_id, start_utc),
    )

    def __repr__(self) -> str:
        return (
            f"<PaycorScheduleShift id={self.id!r} "
            f"emp={self.employee_id!r} "
            f"{self.start_utc}→{self.end_utc}>"
        )

    @property
    def duration_hours(self) -> float | None:
        """Calculate shift duration in hours."""
        if self.start_utc and self.end_utc:
            delta = self.end_utc - self.start_utc
            return delta.total_seconds() / 3600.0
        return None