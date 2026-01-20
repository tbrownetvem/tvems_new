# app/models/incident_provider.py
"""
IncidentProvider Model - Junction table linking incidents to providers.

This junction table enables crew-based analysis and reporting by linking
each incident to the providers (crew members) who worked on it.

KEY FEATURES:
- Supports both legacy (pre-May 2023) and ESO (post-May 2023) incidents
- Tracks crew position (1-4) and role name
- Denormalizes employee_id for performance (from crosswalk)
- Denormalizes incident_date for fast time-based filtering

CREW POSITIONS:
1 = Attendant (medic in charge)
2 = Driver
3 = Crew 3 (third crew member)
4 = Crew 4 (fourth crew member)

ROLE NAMES:
- 'attendant' - Crew position 1, primary care provider
- 'driver' - Crew position 2, apparatus operator
- 'crew_3' - Crew position 3, additional crew
- 'crew_4' - Crew position 4, additional crew
- 'other' - Non-standard roles

DATA POPULATION:
- Legacy era: Populated by scripts/populate_incident_providers.py (one-time)
- ESO era: Populated by ESO sync DAG task (ongoing)

SCHEMA: legacy_access
MANAGED BY: Alembic migration 20260117_03
"""
from __future__ import annotations

from datetime import date, datetime
from typing import Optional, TYPE_CHECKING

from sqlalchemy import CheckConstraint, Index, UniqueConstraint
from sqlalchemy import String, Integer, Text, Date, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.extensions import db

if TYPE_CHECKING:
    from app.models.employee import Employee


class IncidentProvider(db.Model):
    """
    Junction table linking incidents to providers with crew roles.

    Enables queries like:
    - "Show all incidents where Employee X was the attendant"
    - "Who was driving on incident Y?"
    - "How many times did Provider Z work as crew 3?"
    - "Average crew size by station"
    - "Provider activity timeline"

    Performance Features:
    - employee_id denormalized from provider_employee_crosswalk
    - incident_date denormalized from incident table
    - Multiple indexes for fast filtering
    """

    __tablename__ = "incident_providers"
    __table_args__ = (
        CheckConstraint(
            "source_system IN ('ESO', 'LEGACY')",
            name='ck_incident_providers_source'
        ),
        CheckConstraint(
            "crew_position IN (1, 2, 3, 4)",
            name='ck_incident_providers_position'
        ),
        CheckConstraint(
            "role_name IN ('attendant', 'driver', 'crew_3', 'crew_4', 'other')",
            name='ck_incident_providers_role'
        ),
        UniqueConstraint(
            'incident_id',
            'crew_position',
            name='uq_incident_provider_position'
        ),
        Index('idx_incident_providers_incident', 'incident_id'),
        Index('idx_incident_providers_provider', 'provider_id'),
        Index('idx_incident_providers_employee', 'employee_id'),
        Index('idx_incident_providers_date', 'incident_date'),
        Index('idx_incident_providers_role', 'role_name'),
        Index('idx_incident_providers_source', 'source_system'),
        Index('idx_incident_providers_employee_date', 'employee_id', 'incident_date'),
        Index('idx_incident_providers_employee_role', 'employee_id', 'role_name'),
        {'schema': 'legacy_access'}
    )

    # ═══════════════════════════════════════════════════════════════════════
    # Primary Key
    # ═══════════════════════════════════════════════════════════════════════

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
        comment="Synthetic primary key"
    )

    # ═══════════════════════════════════════════════════════════════════════
    # Incident Reference
    # ═══════════════════════════════════════════════════════════════════════

    incident_id: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        index=True,
        comment="References eso_record_id from incidents (ESO GUID or LEGACY-{prid})"
    )

    source_system: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        index=True,
        comment="Source: 'ESO' or 'LEGACY'"
    )

    # ═══════════════════════════════════════════════════════════════════════
    # Provider Reference (Unified)
    # ═══════════════════════════════════════════════════════════════════════

    provider_id: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        index=True,
        comment="FK to legacy_access.legacy_provider_derived.legacy_provider_id"
    )

    provider_name_raw: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="Denormalized: original provider name for easy reference"
    )

    # ═══════════════════════════════════════════════════════════════════════
    # Employee Link (Denormalized for Performance)
    # ═══════════════════════════════════════════════════════════════════════

    employee_id: Mapped[Optional[str]] = mapped_column(
        String(36),
        ForeignKey('employees.id', ondelete='SET NULL'),
        nullable=True,
        index=True,
        comment="FK to employees.id - resolved via provider_employee_crosswalk"
    )

    # ═══════════════════════════════════════════════════════════════════════
    # Role Information
    # ═══════════════════════════════════════════════════════════════════════

    crew_position: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        comment="Crew position: 1=attendant, 2=driver, 3=crew_3, 4=crew_4"
    )

    role_name: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        index=True,
        comment="Role name: 'attendant', 'driver', 'crew_3', 'crew_4', 'other'"
    )

    # ═══════════════════════════════════════════════════════════════════════
    # Incident Date (Denormalized for Filtering)
    # ═══════════════════════════════════════════════════════════════════════

    incident_date: Mapped[Optional[date]] = mapped_column(
        Date,
        nullable=True,
        index=True,
        comment="Denormalized: incident date for easy time-based filtering"
    )

    # ═══════════════════════════════════════════════════════════════════════
    # Audit Trail
    # ═══════════════════════════════════════════════════════════════════════

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=db.text('now()'),
        comment="When record was created"
    )

    # ═══════════════════════════════════════════════════════════════════════
    # Helper Methods
    # ═══════════════════════════════════════════════════════════════════════

    @property
    def is_attendant(self) -> bool:
        """Check if this provider was the attendant (crew position 1)."""
        return self.crew_position == 1 or self.role_name == 'attendant'

    @property
    def is_driver(self) -> bool:
        """Check if this provider was the driver (crew position 2)."""
        return self.crew_position == 2 or self.role_name == 'driver'

    @property
    def has_employee_link(self) -> bool:
        """Check if this provider is linked to an employee."""
        return self.employee_id is not None

    def __repr__(self) -> str:
        return (
            f"<IncidentProvider "
            f"incident={self.incident_id[:20]}... "
            f"role={self.role_name} "
            f"provider={self.provider_name_raw}>"
        )