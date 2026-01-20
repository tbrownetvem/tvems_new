# app/models/provider_employee_crosswalk.py
"""
ProviderEmployeeCrosswalk - THE unified crosswalk for all provider-to-employee mappings.

This is the SINGLE SOURCE OF TRUTH for mapping crew/providers from all source systems
to canonical Paycor employee records.

CONSOLIDATED FROM (Jan 2026):
- unified.employee_crosswalk (deleted)
- unified.employee_crosswalk_overrides (deleted)
- public.eso_employee_crosswalk (deleted)
→ All functionality now in this single table

SUPPORTED SOURCE SYSTEMS:
- LEGACY: Crew names from pr_main (Access database, pre-May 2023)
- ESO: Providers from ESO incident data (May 2023+)
- ALADTEC: Members from Aladtec scheduling system (current)

IMPORTANT - PAYCOR EPOCH:
Paycor was implemented ~early 2023. Legacy providers from before this date
may NOT have a corresponding Paycor employee record. The employee_id column
is NULLABLE to support these historical providers.

ARCHITECTURE:
┌─────────────────────────────────────────────────────────────────┐
│   Legacy Provider ──┐                                           │
│   (pr_main crew)    │                                           │
│                     │      ┌──────────────────────────────┐     │
│   ESO Provider ─────┼─────►│ provider_employee_crosswalk │     │
│   (eso_provider)    │      │                              │     │
│                     │      │  employee_id ───────────────┼──►  employees.id
│   Aladtec Member ───┘      │  (nullable for pre-Paycor)  │     │  (Paycor GUID)
│                            └──────────────────────────────┘     │
└─────────────────────────────────────────────────────────────────┘

USAGE:
    # Get all provider mappings for an employee
    employee = Employee.query.get(employee_id)
    for xw in employee.provider_crosswalks:
        print(f"{xw.provider_source}: {xw.provider_name_raw}")

    # Find unmapped legacy providers
    unmapped = ProviderEmployeeCrosswalk.query.filter_by(
        provider_source='LEGACY',
        employee_id=None
    ).all()

    # Get high-confidence matches
    good_matches = ProviderEmployeeCrosswalk.query.filter(
        ProviderEmployeeCrosswalk.match_confidence >= 80
    ).all()
"""
from __future__ import annotations

from datetime import datetime
from typing import Optional, List

from sqlalchemy import (
    Index,
    CheckConstraint,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import relationship

from app.extensions import db


class ProviderEmployeeCrosswalk(db.Model):
    """
    Master crosswalk mapping providers from all systems to canonical employees.

    This table enables:
    1. Unified crew tracking across all source systems
    2. Historical provider activity analysis (even pre-Paycor)
    3. Payroll integration (providers → employees → pay records)
    4. Operations dashboards with complete crew information

    Match Confidence Scale:
    - 100: Exact match (same ID, email, or verified manually)
    - 80-99: High confidence fuzzy match (name + other attributes)
    - 60-79: Medium confidence (name similarity only)
    - 40-59: Low confidence (requires verification)
    - < 40: Very uncertain (should be manually reviewed)
    - NULL: Pre-Paycor provider (no match possible)

    Match Methods:
    - EXACT: Direct ID or email match
    - FUZZY: Algorithmic name matching (Levenshtein, trigram, etc.)
    - MANUAL: Human-verified match
    - AUTOMATED: System-generated from business rules
    - NONE: Pre-Paycor provider, no match attempted
    """
    __tablename__ = "provider_employee_crosswalk"

    # ═══════════════════════════════════════════════════════════════════
    # Primary Key
    # ═══════════════════════════════════════════════════════════════════
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)

    # ═══════════════════════════════════════════════════════════════════
    # Source System Identification
    # ═══════════════════════════════════════════════════════════════════
    provider_source = db.Column(
        db.String(32),
        nullable=False,
        comment="Source system: 'LEGACY', 'ESO', or 'ALADTEC'"
    )

    provider_name_raw = db.Column(
        db.Text,
        nullable=True,
        comment="Original provider name from source (e.g., 'Brown, Tim')"
    )

    # ═══════════════════════════════════════════════════════════════════
    # Source-Specific Provider IDs (exactly one should be populated)
    # ═══════════════════════════════════════════════════════════════════

    # Legacy Access provider ID (from legacy_provider_derived)
    legacy_provider_id = db.Column(
        db.Integer,
        nullable=True,
        comment="FK to legacy_access.legacy_provider_derived.legacy_provider_id"
    )

    # ESO provider ID (agencypersonid from eso_provider_mirror)
    eso_provider_id = db.Column(
        db.String(128),
        nullable=True,
        comment="FK to legacy_access.eso_provider_mirror.agencypersonid"
    )

    # Aladtec member ID
    aladtec_member_id = db.Column(
        db.Integer,
        nullable=True,
        comment="FK to aladtec_members.member_id"
    )

    # ═══════════════════════════════════════════════════════════════════
    # Target Employee (NULLABLE for pre-Paycor providers)
    # ═══════════════════════════════════════════════════════════════════
    employee_id = db.Column(
        db.String(36),
        db.ForeignKey("employees.id", ondelete="SET NULL"),
        nullable=True,  # NULLABLE for providers predating Paycor epoch (~2023)
        index=True,
        comment="FK to employees.id (Paycor GUID) - NULL for pre-Paycor providers"
    )

    # ═══════════════════════════════════════════════════════════════════
    # Pre-Paycor Tracking
    # ═══════════════════════════════════════════════════════════════════
    is_pre_paycor = db.Column(
        db.Boolean,
        nullable=False,
        default=False,
        server_default=text("false"),
        comment="True if provider predates Paycor epoch (~2023) and cannot be matched"
    )

    last_activity_date = db.Column(
        db.Date,
        nullable=True,
        comment="Last known activity date for this provider (for historical tracking)"
    )

    # ═══════════════════════════════════════════════════════════════════
    # Match Quality Metrics
    # ═══════════════════════════════════════════════════════════════════
    match_confidence = db.Column(
        db.Numeric(5, 2),
        nullable=True,
        comment="Confidence score 0-100 for this match (NULL if pre-Paycor)"
    )

    match_method = db.Column(
        db.String(32),
        nullable=True,
        comment="How match was made: EXACT, FUZZY, MANUAL, AUTOMATED, NONE"
    )

    match_score = db.Column(
        db.Numeric(5, 2),
        nullable=True,
        comment="Raw similarity score from fuzzy matching algorithm"
    )

    match_notes = db.Column(
        db.Text,
        nullable=True,
        comment="Details about why/how match was made, or why no match exists"
    )

    # ═══════════════════════════════════════════════════════════════════
    # Status & Verification
    # ═══════════════════════════════════════════════════════════════════
    is_active = db.Column(
        db.Boolean,
        nullable=False,
        default=True,
        server_default=text("true"),
        comment="Whether this mapping is currently active"
    )

    is_verified = db.Column(
        db.Boolean,
        nullable=False,
        default=False,
        server_default=text("false"),
        comment="Has this match been manually reviewed and confirmed?"
    )

    verified_by = db.Column(
        db.String(128),
        nullable=True,
        comment="Username who verified the match"
    )

    verified_at = db.Column(
        db.DateTime(timezone=True),
        nullable=True,
        comment="When match was verified"
    )

    # ═══════════════════════════════════════════════════════════════════
    # Audit Trail
    # ═══════════════════════════════════════════════════════════════════
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )

    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now()
    )

    created_by = db.Column(
        db.String(128),
        nullable=True,
        comment="User or system that created this mapping"
    )

    # ═══════════════════════════════════════════════════════════════════
    # Relationships
    # ═══════════════════════════════════════════════════════════════════
    employee = relationship(
        "Employee",
        back_populates="provider_crosswalks",
        foreign_keys=[employee_id],
        lazy="select"
    )

    # Note: We don't create FK relationships to legacy_access tables
    # since those are managed outside Alembic (FDW/import tables)

    # ═══════════════════════════════════════════════════════════════════
    # Table Arguments
    # ═══════════════════════════════════════════════════════════════════
    __table_args__ = (
        # Unique constraints - only one mapping per provider ID per source
        # PostgreSQL treats NULLs as distinct, so multiple NULLs are allowed
        UniqueConstraint(
            'provider_source', 'legacy_provider_id',
            name='uq_crosswalk_legacy'
        ),
        UniqueConstraint(
            'provider_source', 'eso_provider_id',
            name='uq_crosswalk_eso'
        ),
        UniqueConstraint(
            'provider_source', 'aladtec_member_id',
            name='uq_crosswalk_aladtec'
        ),

        # Check constraints
        CheckConstraint(
            "provider_source IN ('LEGACY', 'ESO', 'ALADTEC')",
            name='ck_crosswalk_source_valid'
        ),
        CheckConstraint(
            "(legacy_provider_id IS NOT NULL) OR "
            "(eso_provider_id IS NOT NULL) OR "
            "(aladtec_member_id IS NOT NULL)",
            name='ck_crosswalk_provider_id_required'
        ),
        CheckConstraint(
            "match_confidence IS NULL OR (match_confidence >= 0 AND match_confidence <= 100)",
            name='ck_crosswalk_confidence_range'
        ),
        # If pre-Paycor, employee_id should be NULL
        CheckConstraint(
            "NOT is_pre_paycor OR employee_id IS NULL",
            name='ck_crosswalk_pre_paycor_no_employee'
        ),

        # Indexes for common query patterns
        Index('ix_crosswalk_source', 'provider_source'),
        Index('ix_crosswalk_employee', 'employee_id'),
        Index('ix_crosswalk_active', 'is_active',
              postgresql_where=text('is_active = true')),
        Index('ix_crosswalk_legacy', 'legacy_provider_id',
              postgresql_where=text('legacy_provider_id IS NOT NULL')),
        Index('ix_crosswalk_eso', 'eso_provider_id',
              postgresql_where=text('eso_provider_id IS NOT NULL')),
        Index('ix_crosswalk_aladtec', 'aladtec_member_id',
              postgresql_where=text('aladtec_member_id IS NOT NULL')),
        Index('ix_crosswalk_verified', 'is_verified',
              postgresql_where=text('is_verified = true')),
        Index('ix_crosswalk_confidence', db.text('match_confidence DESC NULLS LAST')),
        Index('ix_crosswalk_pre_paycor', 'is_pre_paycor',
              postgresql_where=text('is_pre_paycor = true')),
        Index('ix_crosswalk_unmatched', 'provider_source',
              postgresql_where=text('employee_id IS NULL AND is_pre_paycor = false')),

        {
            'comment': 'Master crosswalk mapping providers from all systems to employees. '
                       'employee_id is nullable for pre-Paycor historical providers.'
        }
    )

    # ═══════════════════════════════════════════════════════════════════
    # String Representations
    # ═══════════════════════════════════════════════════════════════════

    def __repr__(self) -> str:
        status = "pre-paycor" if self.is_pre_paycor else (
            f"employee={self.employee_id}" if self.employee_id else "unmatched"
        )
        return (
            f"<ProviderEmployeeCrosswalk(id={self.id}, "
            f"source={self.provider_source}, "
            f"{status}, "
            f"confidence={self.match_confidence})>"
        )

    def __str__(self) -> str:
        name = self.provider_name_raw or f"{self.provider_source} provider"
        if self.is_pre_paycor:
            return f"{name} (pre-Paycor)"
        elif self.employee_id:
            return f"{name} → {self.employee_id}"
        else:
            return f"{name} (unmatched)"

    # ═══════════════════════════════════════════════════════════════════
    # Helper Properties
    # ═══════════════════════════════════════════════════════════════════

    @property
    def is_matched(self) -> bool:
        """Return True if this provider is matched to an employee."""
        return self.employee_id is not None

    @property
    def is_high_confidence(self) -> bool:
        """Return True if match confidence is >= 80."""
        return self.match_confidence is not None and self.match_confidence >= 80

    @property
    def needs_review(self) -> bool:
        """
        Return True if this mapping should be manually reviewed.

        Conditions:
        - Not verified AND
        - Either: no match, low confidence (<60), or pre-Paycor
        """
        if self.is_verified:
            return False
        if self.is_pre_paycor:
            return True  # Pre-Paycor providers should be reviewed for potential matches
        if self.employee_id is None:
            return True
        if self.match_confidence is None or self.match_confidence < 60:
            return True
        return False

    @property
    def provider_id(self) -> Optional[str]:
        """Get the provider ID regardless of source system."""
        if self.legacy_provider_id:
            return str(self.legacy_provider_id)
        elif self.eso_provider_id:
            return self.eso_provider_id
        elif self.aladtec_member_id:
            return str(self.aladtec_member_id)
        return None

    # ═══════════════════════════════════════════════════════════════════
    # Helper Methods
    # ═══════════════════════════════════════════════════════════════════

    def verify(self, username: str) -> None:
        """Mark this match as verified by the given user."""
        self.is_verified = True
        self.verified_by = username
        self.verified_at = datetime.utcnow()

    def deactivate(self, username: Optional[str] = None, reason: Optional[str] = None) -> None:
        """Mark this mapping as inactive (soft delete)."""
        self.is_active = False
        note = f"Deactivated at {datetime.utcnow()}"
        if username:
            note += f" by {username}"
        if reason:
            note += f": {reason}"
        self.match_notes = f"{self.match_notes or ''}\n{note}".strip()

    def mark_pre_paycor(self, last_activity: Optional[datetime] = None) -> None:
        """
        Mark this provider as pre-Paycor (cannot be matched).

        Args:
            last_activity: The last known activity date for this provider
        """
        self.is_pre_paycor = True
        self.employee_id = None
        self.match_method = 'NONE'
        self.match_confidence = None
        self.match_notes = (self.match_notes or '') + '\nMarked as pre-Paycor provider'
        if last_activity:
            self.last_activity_date = last_activity.date() if isinstance(last_activity, datetime) else last_activity

    def to_dict(self) -> dict:
        """Convert to dictionary for API responses."""
        return {
            'id': self.id,
            'provider_source': self.provider_source,
            'provider_name_raw': self.provider_name_raw,
            'provider_id': self.provider_id,
            'legacy_provider_id': self.legacy_provider_id,
            'eso_provider_id': self.eso_provider_id,
            'aladtec_member_id': self.aladtec_member_id,
            'employee_id': self.employee_id,
            'is_pre_paycor': self.is_pre_paycor,
            'last_activity_date': self.last_activity_date.isoformat() if self.last_activity_date else None,
            'match_method': self.match_method,
            'match_confidence': float(self.match_confidence) if self.match_confidence else None,
            'match_score': float(self.match_score) if self.match_score else None,
            'match_notes': self.match_notes,
            'is_active': self.is_active,
            'is_verified': self.is_verified,
            'verified_by': self.verified_by,
            'verified_at': self.verified_at.isoformat() if self.verified_at else None,
            'is_matched': self.is_matched,
            'is_high_confidence': self.is_high_confidence,
            'needs_review': self.needs_review,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }

    # ═══════════════════════════════════════════════════════════════════
    # Class Methods for Common Queries
    # ═══════════════════════════════════════════════════════════════════

    @classmethod
    def get_unmatched(cls, source: Optional[str] = None) -> List['ProviderEmployeeCrosswalk']:
        """
        Get providers that need matching (not pre-Paycor, no employee link).

        Args:
            source: Optional filter by provider_source ('LEGACY', 'ESO', 'ALADTEC')
        """
        query = cls.query.filter(
            cls.employee_id.is_(None),
            cls.is_pre_paycor == False,
            cls.is_active == True
        )
        if source:
            query = query.filter(cls.provider_source == source)
        return query.all()

    @classmethod
    def get_pre_paycor(cls) -> List['ProviderEmployeeCrosswalk']:
        """Get all pre-Paycor providers."""
        return cls.query.filter(
            cls.is_pre_paycor == True,
            cls.is_active == True
        ).all()

    @classmethod
    def get_by_employee(cls, employee_id: str) -> List['ProviderEmployeeCrosswalk']:
        """Get all provider mappings for a specific employee."""
        return cls.query.filter(
            cls.employee_id == employee_id,
            cls.is_active == True
        ).all()

    @classmethod
    def find_by_provider(
            cls,
            source: str,
            provider_id: int | str
    ) -> Optional['ProviderEmployeeCrosswalk']:
        """
        Find crosswalk entry by source and provider ID.

        Args:
            source: 'LEGACY', 'ESO', or 'ALADTEC'
            provider_id: The provider's ID in the source system
        """
        if source == 'LEGACY':
            return cls.query.filter_by(
                provider_source='LEGACY',
                legacy_provider_id=int(provider_id)
            ).first()
        elif source == 'ESO':
            return cls.query.filter_by(
                provider_source='ESO',
                eso_provider_id=str(provider_id)
            ).first()
        elif source == 'ALADTEC':
            return cls.query.filter_by(
                provider_source='ALADTEC',
                aladtec_member_id=int(provider_id)
            ).first()
        return None