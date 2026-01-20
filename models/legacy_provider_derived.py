# app/models/legacy_provider_derived.py
"""
LegacyProviderDerived Model - Aggregated provider statistics from legacy Access DB.

This table contains unique providers extracted from pr_main crew columns
(crew_1_name through crew_4_name) with aggregated statistics.

NAME FORMAT:
Legacy crew names are stored in "Last, First" format (comma-separated).
Examples: "Smith, John", "Brown, Robert", "Jones, Mary"

AGGREGATED STATISTICS:
- Total incidents per provider
- Role distribution (attendant, driver, crew 3, crew 4)
- Date range of activity (first/last seen)
- Name parsing flags

DATA POPULATION:
Populated by scripts/populate_legacy_providers.py after Access DB import.
This is a ONE-TIME operation - table is static after initial population.

USE CASES:
- Employee matching via fuzzy name matching
- Historical crew analysis
- Provider activity reports
- Data quality assessment (name parsing issues)

SCHEMA: legacy_access
MANAGED BY: Alembic migration 20260117_02
"""
from __future__ import annotations

from datetime import date, datetime
from typing import Optional

from sqlalchemy import Index, Integer, Text, Date, DateTime, Boolean
from sqlalchemy.orm import Mapped, mapped_column

from app.extensions import db


class LegacyProviderDerived(db.Model):
    """
    Unique providers extracted from pr_main crew columns.

    Contains aggregated statistics about each provider's activity
    in the legacy era (pre-May 2023).

    Name Parsing:
    - provider_name_raw: Original "Last, First" from pr_main
    - provider_last_name: Parsed last name
    - provider_first_name: Parsed first name
    - provider_name_normalized: Lowercase, trimmed for matching
    - name_parse_issue: TRUE if parsing encountered issues

    Activity Statistics:
    - total_incidents: Times on any incident
    - attendant_count: Times as crew_1
    - driver_count: Times as crew_2
    - crew_3_count: Times as crew_3
    - crew_4_count: Times as crew_4
    """

    __tablename__ = "legacy_provider_derived"
    __table_args__ = (
        Index('idx_legacy_provider_name_norm', 'provider_name_normalized'),
        Index('idx_legacy_provider_last_name', 'provider_last_name'),
        Index('idx_legacy_provider_first_name', 'provider_first_name'),
        Index('idx_legacy_provider_dates', 'first_seen_date', 'last_seen_date'),
        Index('idx_legacy_provider_total_incidents', 'total_incidents'),
        {'schema': 'legacy_access'}
    )

    # ═══════════════════════════════════════════════════════════════════════
    # Primary Key
    # ═══════════════════════════════════════════════════════════════════════

    legacy_provider_id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
        comment="Synthetic primary key"
    )

    # ═══════════════════════════════════════════════════════════════════════
    # Name Information
    # ═══════════════════════════════════════════════════════════════════════

    provider_name_raw: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        unique=True,
        comment="Original crew name from pr_main (e.g., 'Smith, John')"
    )

    provider_last_name: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        index=True,
        comment="Parsed last name"
    )

    provider_first_name: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        index=True,
        comment="Parsed first name"
    )

    provider_name_normalized: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        index=True,
        comment="Lowercase, trimmed for fuzzy matching"
    )

    # ═══════════════════════════════════════════════════════════════════════
    # Activity Metadata
    # ═══════════════════════════════════════════════════════════════════════

    first_seen_date: Mapped[Optional[date]] = mapped_column(
        Date,
        nullable=True,
        comment="Earliest incident date this provider appears on"
    )

    last_seen_date: Mapped[Optional[date]] = mapped_column(
        Date,
        nullable=True,
        comment="Latest incident date this provider appears on"
    )

    total_incidents: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        server_default='0',
        index=True,
        comment="Total number of incidents this provider appears on"
    )

    attendant_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        server_default='0',
        comment="Times as crew_1 (attendant/medic in charge)"
    )

    driver_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        server_default='0',
        comment="Times as crew_2 (driver)"
    )

    crew_3_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        server_default='0',
        comment="Times as crew_3 (third crew member)"
    )

    crew_4_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        server_default='0',
        comment="Times as crew_4 (fourth crew member)"
    )

    # ═══════════════════════════════════════════════════════════════════════
    # Data Quality Flags
    # ═══════════════════════════════════════════════════════════════════════
    # Note: has_first_name and has_last_name are GENERATED columns in DB
    # They're not defined here since SQLAlchemy doesn't fully support them yet

    name_parse_issue: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default=db.text('false'),
        comment="True if name parsing was problematic (non-standard format)"
    )

    # ═══════════════════════════════════════════════════════════════════════
    # Audit Trail
    # ═══════════════════════════════════════════════════════════════════════

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=db.text('CURRENT_TIMESTAMP'),
        comment="When record was created"
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=db.text('CURRENT_TIMESTAMP'),
        comment="When record was last updated"
    )

    # ═══════════════════════════════════════════════════════════════════════
    # Helper Properties
    # ═══════════════════════════════════════════════════════════════════════

    @property
    def full_name(self) -> str:
        """Return full name in 'First Last' format."""
        if self.provider_first_name and self.provider_last_name:
            return f"{self.provider_first_name} {self.provider_last_name}"
        return self.provider_name_raw

    @property
    def activity_span_days(self) -> Optional[int]:
        """Calculate days between first and last seen."""
        if self.first_seen_date and self.last_seen_date:
            return (self.last_seen_date - self.first_seen_date).days
        return None

    @property
    def primary_role(self) -> str:
        """Determine primary role based on highest count."""
        role_counts = {
            'attendant': self.attendant_count,
            'driver': self.driver_count,
            'crew_3': self.crew_3_count,
            'crew_4': self.crew_4_count,
        }
        if max(role_counts.values()) == 0:
            return 'unknown'
        return max(role_counts, key=role_counts.get)  # type: ignore

    @property
    def is_active_provider(self) -> bool:
        """Check if provider worked on multiple incidents."""
        return self.total_incidents > 1

    @property
    def needs_review(self) -> bool:
        """Check if this provider record needs manual review."""
        return (
                self.name_parse_issue or
                self.provider_first_name is None or
                self.provider_last_name is None
        )

    def __repr__(self) -> str:
        return (
            f"<LegacyProviderDerived "
            f"id={self.legacy_provider_id} "
            f"name='{self.provider_name_raw}' "
            f"incidents={self.total_incidents}>"
        )