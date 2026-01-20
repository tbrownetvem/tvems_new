# app/models/ops_analytics.py
"""
SQLAlchemy models for Ops Analytics tables.

These tables were previously created by SQL files but should be managed by Alembic
for proper schema versioning and migration support.

Tables:
- reporting_norm.category_map (from 11_category_map_table.sql)
- legacy_access.legacy_provider_derived (from 85_provider_sync_system.sql)
- public.provider_employee_crosswalk (from 85_provider_sync_system.sql)
- ops.provider_sync_log (from 85_provider_sync_system.sql)
- legacy_access.incident_providers (from legacy_provider_setup.sql)

Migration: After creating these models, run:
    alembic revision --autogenerate -m "add_ops_analytics_tables"
    alembic upgrade head
"""

from datetime import datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    Column, Integer, BigInteger, String, Text, Boolean,
    Numeric, Date, DateTime, Index, UniqueConstraint,
    CheckConstraint, ForeignKey, text
)
from sqlalchemy.dialects.postgresql import TIMESTAMP
from sqlalchemy.sql import func

from app.extensions import db


# =============================================================================
# Schema: reporting_norm
# =============================================================================

class CategoryMap(db.Model):
    """
    Normalization mapping table for categorical values.

    Used by reporting_norm.resolve_map() function to normalize raw values
    from incidents (unit names, facility names, people names, CAD codes, etc.)
    into standardized display values and keys.

    Previously: 11_category_map_table.sql
    """
    __tablename__ = 'category_map'
    __table_args__ = (
        Index('ix_category_map_col', 'column_name'),
        Index('ix_category_map_pri', 'column_name', 'rule_priority'),
        {'schema': 'reporting_norm'}
    )

    # Composite primary key
    column_name = Column(String, primary_key=True, nullable=False,
                         comment='Column being normalized (e.g., unit, dest_location_name)')
    source_system = Column(String, primary_key=True, nullable=False,
                           comment='ESO, LEGACY, or ALL')
    raw_value = Column(String, primary_key=True, nullable=True,
                       comment='Original value to match (NULL = default rule)')

    # Normalized output
    norm_value = Column(String, nullable=False,
                        comment='Display-friendly normalized value')
    norm_key = Column(String, nullable=False,
                      comment='Stable lowercase key for grouping/filtering')

    # Rule configuration
    rule_priority = Column(Integer, nullable=False, default=200,
                           comment='Lower number = higher priority')
    is_active = Column(Boolean, nullable=False, default=True,
                       comment='Whether this rule is active')
    rule_source = Column(String, nullable=False, default='seed',
                         comment='Origin of rule: seed, auto, manual')

    # Audit
    created_at = Column(TIMESTAMP(timezone=True), nullable=False,
                        server_default=func.now())


# =============================================================================
# Schema: legacy_access
# =============================================================================

class LegacyProviderDerived(db.Model):
    """
    Unique providers extracted from pr_main crew columns.

    Names are typically in "Last, First" format. This table derives unique
    providers from historical incident data and tracks their activity metrics.

    Previously: 85_provider_sync_system.sql (also legacy_provider_setup.sql)
    """
    __tablename__ = 'legacy_provider_derived'
    __table_args__ = (
        Index('idx_legacy_provider_name_norm', 'provider_name_normalized'),
        Index('idx_legacy_provider_last_name', 'provider_last_name'),
        Index('idx_legacy_provider_first_name', 'provider_first_name'),
        Index('idx_legacy_provider_dates', 'first_seen_date', 'last_seen_date'),
        {'schema': 'legacy_access'}
    )

    legacy_provider_id = Column(Integer, primary_key=True, autoincrement=True)

    # Name information
    provider_name_raw = Column(Text, nullable=False, unique=True,
                               comment='Original "Last, First" from pr_main')
    provider_last_name = Column(Text, nullable=True,
                                comment='Parsed last name')
    provider_first_name = Column(Text, nullable=True,
                                 comment='Parsed first name')
    provider_name_normalized = Column(Text, nullable=True,
                                      comment='Lowercase, trimmed for matching')

    # Activity metrics
    first_seen_date = Column(Date, nullable=True,
                             comment='Earliest incident date')
    last_seen_date = Column(Date, nullable=True,
                            comment='Latest incident date')
    total_incidents = Column(Integer, default=0,
                             comment='Total times on any incident')
    attendant_count = Column(Integer, default=0,
                             comment='Times as crew_1 (attendant)')
    driver_count = Column(Integer, default=0,
                          comment='Times as crew_2 (driver)')
    crew_3_count = Column(Integer, default=0,
                          comment='Times as crew_3')
    crew_4_count = Column(Integer, default=0,
                          comment='Times as crew_4')

    # Data quality flags
    # Note: has_first_name and has_last_name are GENERATED columns in SQL
    # SQLAlchemy doesn't natively support GENERATED ALWAYS AS, so we compute in Python
    name_parse_issue = Column(Boolean, default=False,
                              comment='True if parsing was problematic')

    # Audit
    created_at = Column(TIMESTAMP(timezone=True), nullable=False,
                        server_default=func.now())
    updated_at = Column(TIMESTAMP(timezone=True), nullable=False,
                        server_default=func.now(), onupdate=func.now())

    @property
    def has_first_name(self) -> bool:
        return bool(self.provider_first_name)

    @property
    def has_last_name(self) -> bool:
        return bool(self.provider_last_name)


class IncidentProviders(db.Model):
    """
    Junction table linking incidents to providers with their roles.

    Enables analysis like "show all incidents where Employee X was the attendant".
    Links incidents (via eso_record_id) to legacy providers and optionally to
    canonical employees.

    Previously: legacy_provider_setup.sql
    """
    __tablename__ = 'incident_providers'
    __table_args__ = (
        Index('idx_incident_providers_incident', 'incident_id'),
        Index('idx_incident_providers_provider', 'provider_id'),
        Index('idx_incident_providers_employee', 'employee_id'),
        Index('idx_incident_providers_date', 'incident_date'),
        Index('idx_incident_providers_role', 'role_name'),
        UniqueConstraint('incident_id', 'crew_position', name='uq_incident_provider_position'),
        CheckConstraint("source_system IN ('ESO', 'LEGACY')", name='ck_source_system'),
        CheckConstraint('crew_position IN (1, 2, 3, 4)', name='ck_crew_position'),
        CheckConstraint("role_name IN ('attendant', 'driver', 'crew_3', 'crew_4', 'other')",
                        name='ck_role_name'),
        {'schema': 'legacy_access'}
    )

    id = Column(Integer, primary_key=True, autoincrement=True)

    # Incident reference
    incident_id = Column(Text, nullable=False,
                         comment='References eso_record_id from incidents')
    source_system = Column(Text, nullable=False,
                           comment='ESO or LEGACY')

    # Provider reference
    provider_id = Column(Integer,
                         ForeignKey('legacy_access.legacy_provider_derived.legacy_provider_id'),
                         nullable=False)
    provider_name_raw = Column(Text, nullable=False,
                               comment='For easy reference')

    # Employee link (denormalized for performance)
    employee_id = Column(Text, ForeignKey('employees.id'), nullable=True)

    # Role information
    crew_position = Column(Integer, nullable=True,
                           comment='1=attendant, 2=driver, 3=crew_3, 4=crew_4')
    role_name = Column(Text, nullable=True,
                       comment='attendant, driver, crew_3, crew_4, other')

    # Incident date (denormalized for easy filtering)
    incident_date = Column(Date, nullable=True)

    # Audit
    created_at = Column(TIMESTAMP(timezone=True), nullable=False,
                        server_default=func.now())


# =============================================================================
# Schema: public
# =============================================================================

class ProviderEmployeeCrosswalk(db.Model):
    """
    Maps providers from various sources to canonical employees.

    Supports providers from:
    - ESO (eso_agencypersonid)
    - LEGACY (legacy_provider_id)
    - Aladtec (aladtec_member_id)

    Match methods include exact name matching and fuzzy matching via pg_trgm.

    Previously: 85_provider_sync_system.sql
    """
    __tablename__ = 'provider_employee_crosswalk'
    __table_args__ = (
        Index('idx_crosswalk_employee', 'employee_id'),
        Index('idx_crosswalk_source', 'provider_source'),
        Index('idx_crosswalk_legacy', 'legacy_provider_id',
              postgresql_where=text('legacy_provider_id IS NOT NULL')),
        Index('idx_crosswalk_active', 'is_active'),
        Index('idx_crosswalk_is_active', 'is_active',
              postgresql_where=text('is_active = TRUE')),
        {'schema': 'public'}
    )

    id = Column(Integer, primary_key=True, autoincrement=True)

    # Provider references (one will be populated based on source)
    legacy_provider_id = Column(Integer, nullable=True)
    eso_agencypersonid = Column(Text, nullable=True)
    aladtec_member_id = Column(Integer, nullable=True)

    # Source identification
    provider_source = Column(Text, nullable=False,
                             comment='ESO, LEGACY, or ALADTEC')
    provider_name_raw = Column(Text, nullable=True,
                               comment='Original provider name for reference')

    # Employee link
    employee_id = Column(Text, nullable=False,
                         comment='References employees.id')

    # Match quality
    match_method = Column(Text, nullable=False,
                          comment='exact_name, fuzzy_name, manual, etc.')
    match_confidence = Column(Numeric(5, 2), nullable=False,
                              comment='0-100 confidence score')
    match_score = Column(Numeric(5, 2), nullable=True,
                         comment='Similarity score from fuzzy matching')
    match_notes = Column(Text, nullable=True,
                         comment='Additional notes about the match')

    # Status
    is_active = Column(Boolean, nullable=False, default=True,
                       comment='Whether this mapping is active')
    is_verified = Column(Boolean, nullable=False, default=False,
                         comment='Whether manually verified')

    # Audit
    created_at = Column(TIMESTAMP(timezone=True), nullable=False,
                        server_default=func.now())
    updated_at = Column(TIMESTAMP(timezone=True), nullable=False,
                        server_default=func.now(), onupdate=func.now())
    created_by = Column(Text, nullable=True, default='system')


# =============================================================================
# Schema: ops
# =============================================================================

class ProviderSyncLog(db.Model):
    """
    Audit log for provider synchronization operations.

    Tracks when provider syncs run, how many records were processed,
    and any errors that occurred.

    Previously: 85_provider_sync_system.sql
    """
    __tablename__ = 'provider_sync_log'
    __table_args__ = (
        Index('idx_sync_log_type', 'sync_type', 'started_at'),
        {'schema': 'ops'}
    )

    id = Column(Integer, primary_key=True, autoincrement=True)

    sync_type = Column(Text, nullable=False,
                       comment='Type of sync: legacy_providers, eso_providers, crosswalk')

    # Timing
    started_at = Column(TIMESTAMP(timezone=True), nullable=False,
                        server_default=func.now())
    completed_at = Column(TIMESTAMP(timezone=True), nullable=True)
    duration_seconds = Column(Numeric(10, 2), nullable=True)

    # Counts
    rows_checked = Column(Integer, nullable=True)
    rows_inserted = Column(Integer, nullable=True)
    rows_updated = Column(Integer, nullable=True)
    rows_skipped = Column(Integer, nullable=True)

    # Status
    status = Column(Text, nullable=False, default='running',
                    comment='running, completed, failed')
    error_message = Column(Text, nullable=True)

    # Trigger info
    triggered_by = Column(Text, nullable=True, default='manual',
                          comment='manual, dag, api')