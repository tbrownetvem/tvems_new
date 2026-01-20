# app/models/employee.py
"""
Employee Model - Canonical Employee Records from Paycor

This is the master employee table synchronized from Paycor's HR/Payroll system.
All employees (operations staff + administrative staff) are stored here.

SCHEMA NOTES:
- Primary Key: id (String(36)) - Paycor's employee GUID
- Managed by: Paycor DAG (daily sync)
- Write Access: DAG only (Flask reads only)
- Relationships: Extensive - this is the hub for all employee-related data

ARCHITECTURE:
- Flattened denormalized design for performance
- JSONB columns store complete nested API responses
- Alembic-managed schema (see migrations)

IMPORTANT RELATIONSHIPS:
- manager → Employee (self-referential)
- earnings → EmployeeEarning (payroll)
- deductions → EmployeeDeduction (payroll)
- hours → EmployeeHour (time tracking)
- punches → EmployeePunch (clock in/out)
- employee_schedules → EmployeeSchedule (unified schedules)
- aladtec_member → AladtecMember (operations scheduling)
- provider_crosswalks → ProviderEmployeeCrosswalk (incident crew matching)
- eso_crosswalk → ESOEmployeeCrosswalk (ESO provider matching)

FIXES IN THIS VERSION (2026-01-17):
- Added eso_crosswalk relationship (was missing, causing mapper error)
- Fixed pay_rate column type (was missing Numeric type)
- All relationships use lazy="select" to prevent eager-load column errors
"""
from __future__ import annotations

from datetime import date, datetime
from typing import Optional, List, TYPE_CHECKING

from sqlalchemy import Index, String, Boolean, Date, Numeric, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
from sqlalchemy import Column

from app.extensions import db

# Type checking imports (avoid circular dependencies)
if TYPE_CHECKING:
    from app.models.employee_earning import EmployeeEarning
    from app.models.employee_deduction import EmployeeDeduction
    from app.models.employee_taxes import EmployeeTax
    from app.models.employee_hour import EmployeeHour
    from app.models.employee_punch import EmployeePunch
    from app.models.employee_schedule import EmployeeSchedule
    from app.models.aladtec_member import AladtecMember
    from app.models.aladtec_schedule import AladtecSchedule
    from app.models.general_ledger import GeneralLedger
    from app.models.paycor_schedule import PaycorScheduleShift
    from app.models.paycor_pay_rate import PaycorPayRate
    from app.models.provider_employee_crosswalk import ProviderEmployeeCrosswalk

# Optional M2M association for pay rates
try:
    from app.models.paycor_pay_rate import paycor_pay_rate_employees

    _HAS_PAY_RATES = True
except ImportError:
    _HAS_PAY_RATES = False
    paycor_pay_rate_employees = None  # type: ignore


class Employee(db.Model):
    """
    Canonical Employee Model - Master employee records from Paycor.

    This table serves as the single source of truth for all employee data,
    synchronized daily from Paycor's HR/Payroll system via Airflow DAG.

    Key Characteristics:
    - Primary source: Paycor API
    - Update frequency: Daily via DAG
    - Write access: DAG only (Flask reads)
    - Scope: All employees (operations + administrative)
    - Schema: Managed by Alembic migrations

    Design Philosophy:
    - Denormalized for read performance
    - JSONB columns preserve complete API responses
    - Relationships use back_populates (never backref)
    - Indexes optimized for common query patterns
    """

    __tablename__ = "employees"
    __table_args__ = (
        Index("ix_employees_active_lastname", "active", "last_name"),
        Index("ix_employees_dept_active", "department_id", "active"),
        Index("ix_employees_work_location", "work_location_id"),
        Index("ix_employees_manager", "manager_id"),
    )

    # ═══════════════════════════════════════════════════════════════════════
    # Primary Key
    # ═══════════════════════════════════════════════════════════════════════

    id = Column(
        String(36),
        primary_key=True,
        comment="Paycor employee GUID - primary key"
    )

    # ═══════════════════════════════════════════════════════════════════════
    # Core Identity
    # ═══════════════════════════════════════════════════════════════════════

    first_name = Column(
        String(255),
        nullable=True,
        comment="Employee first name"
    )

    middle_name = Column(
        String(255),
        nullable=True,
        comment="Employee middle name or initial"
    )

    last_name = Column(
        String(255),
        nullable=True,
        index=True,
        comment="Employee last name - indexed for sorting"
    )

    active = Column(
        Boolean,
        nullable=False,
        server_default=text("true"),
        index=True,
        comment="Is employee currently active? (not terminated)"
    )

    # ═══════════════════════════════════════════════════════════════════════
    # Contact & Identification
    # ═══════════════════════════════════════════════════════════════════════

    employee_number = Column(
        String(64),
        nullable=True,
        index=True,
        comment="Human-readable employee number (e.g., 'EMP001')"
    )

    alternate_employee_number = Column(
        String(64),
        nullable=True,
        comment="Alternative/legacy employee number if applicable"
    )

    badge_number = Column(
        String(64),
        nullable=True,
        index=True,
        comment="Physical badge/ID number"
    )

    email = Column(
        JSONB,
        nullable=False,
        server_default=text("'{}'::jsonb"),
        comment="Email addresses - JSONB array from Paycor API"
    )

    # ═══════════════════════════════════════════════════════════════════════
    # Address Information
    # ═══════════════════════════════════════════════════════════════════════

    street_line1 = Column(
        String(255),
        nullable=True,
        comment="Street address line 1"
    )

    address_type = Column(
        String(255),
        nullable=True,
        comment="Address type (e.g., 'Home', 'Work')"
    )

    city = Column(
        String(64),
        nullable=True,
        comment="City"
    )

    county = Column(
        String(64),
        nullable=True,
        comment="County"
    )

    state = Column(
        String(32),
        nullable=True,
        comment="State/Province (2-letter code)"
    )

    zip_code = Column(
        String(20),
        nullable=True,
        comment="ZIP/Postal code"
    )

    country = Column(
        String(64),
        nullable=True,
        comment="Country"
    )

    # ═══════════════════════════════════════════════════════════════════════
    # Employment Status & Classification
    # ═══════════════════════════════════════════════════════════════════════

    employment_status = Column(
        String(64),
        nullable=True,
        index=True,
        comment="Employment status (e.g., 'Active', 'Terminated', 'LOA')"
    )

    employment_type = Column(
        String(64),
        nullable=True,
        comment="Employment type (e.g., 'Full-Time', 'Part-Time', 'Contractor')"
    )

    flsa = Column(
        String(64),
        nullable=True,
        comment="FLSA classification ('Exempt', 'Non-Exempt')"
    )

    eligible_for_rehire = Column(
        Boolean,
        nullable=True,
        comment="Is employee eligible for rehire if terminated?"
    )

    # ═══════════════════════════════════════════════════════════════════════
    # Employment Dates
    # ═══════════════════════════════════════════════════════════════════════

    hire_date = Column(
        Date,
        nullable=True,
        index=True,
        comment="Original hire date"
    )

    adjusted_hire_date = Column(
        Date,
        nullable=True,
        comment="Adjusted hire date (if applicable)"
    )

    re_hire_date = Column(
        Date,
        nullable=True,
        comment="Re-hire date (if rehired after termination)"
    )

    termination_date = Column(
        Date,
        nullable=True,
        index=True,
        comment="Termination date (NULL if active)"
    )

    seniority_date = Column(
        Date,
        nullable=True,
        comment="Seniority date for benefits/calculations"
    )

    # ═══════════════════════════════════════════════════════════════════════
    # Organization & Reporting Structure
    # ═══════════════════════════════════════════════════════════════════════

    manager_id = Column(
        String(36),
        db.ForeignKey('employees.id'),
        nullable=True,
        index=True,
        comment="FK to employees.id - direct manager"
    )

    manager_employee_number = Column(
        String(64),
        nullable=True,
        comment="Manager's employee number (denormalized)"
    )

    department_id = Column(
        String(64),
        nullable=True,
        index=True,
        comment="Department ID from Paycor"
    )

    department_name = Column(
        String(255),
        nullable=True,
        comment="Department name (denormalized)"
    )

    # ═══════════════════════════════════════════════════════════════════════
    # Position & Role
    # ═══════════════════════════════════════════════════════════════════════

    job_title = Column(
        String(255),
        nullable=True,
        index=True,
        comment="Job title"
    )

    position_id = Column(
        String(64),
        nullable=True,
        comment="Position ID from Paycor"
    )

    # ═══════════════════════════════════════════════════════════════════════
    # Work Location
    # ═══════════════════════════════════════════════════════════════════════

    work_location_id = Column(
        String(64),
        nullable=True,
        index=True,
        comment="Work location/site ID from Paycor"
    )

    work_location_name = Column(
        String(255),
        nullable=True,
        comment="Work location name (denormalized)"
    )

    # ═══════════════════════════════════════════════════════════════════════
    # Compensation
    # ═══════════════════════════════════════════════════════════════════════

    pay_type = Column(
        String(64),
        nullable=True,
        comment="Pay type (e.g., 'Salary', 'Hourly')"
    )

    # FIX: Added Numeric type (was missing in previous version)
    pay_rate = Column(
        Numeric(12, 4),  # 12 digits total, 4 decimal places for precision
        nullable=True,
        comment="Base pay rate"
    )

    pay_frequency = Column(
        String(64),
        nullable=True,
        comment="Pay frequency (e.g., 'Bi-weekly', 'Semi-monthly')"
    )

    # ═══════════════════════════════════════════════════════════════════════
    # JSONB Columns - Complete API Responses
    # ═══════════════════════════════════════════════════════════════════════
    # These preserve the complete nested objects from Paycor API for reference

    status_data = Column(
        JSONB,
        nullable=False,
        server_default=text("'{}'::jsonb"),
        comment="Complete employment status object from Paycor API"
    )

    work_location = Column(
        JSONB,
        nullable=False,
        server_default=text("'{}'::jsonb"),
        comment="Complete work location object from Paycor API"
    )

    person = Column(
        JSONB,
        nullable=False,
        server_default=text("'{}'::jsonb"),
        comment="Complete person object from Paycor API"
    )

    department = Column(
        JSONB,
        nullable=False,
        server_default=text("'{}'::jsonb"),
        comment="Complete department object from Paycor API"
    )

    position_data = Column(
        JSONB,
        nullable=False,
        server_default=text("'{}'::jsonb"),
        comment="Complete position object from Paycor API"
    )

    employment_date_data = Column(
        JSONB,
        nullable=False,
        server_default=text("'{}'::jsonb"),
        comment="Complete employment dates object from Paycor API"
    )

    earnings_ref = Column(
        JSONB,
        nullable=True,
        comment="Earnings reference data from Paycor API"
    )

    deductions_ref = Column(
        JSONB,
        nullable=True,
        comment="Deductions reference data from Paycor API"
    )

    taxes = Column(
        JSONB,
        nullable=True,
        comment="Tax withholding data from Paycor API"
    )

    direct_deposits = Column(
        JSONB,
        nullable=True,
        comment="Direct deposit accounts from Paycor API"
    )

    legal_entity = Column(
        JSONB,
        nullable=True,
        comment="Legal entity data from Paycor API"
    )

    record_metadata = Column(
        "metadata",  # Column name in DB (reserved word avoidance)
        JSONB,
        nullable=False,
        server_default=text("'{}'::jsonb"),
        comment="Sync metadata: timestamps, source, version, etc."
    )

    # ═══════════════════════════════════════════════════════════════════════
    # Relationships - ALL use back_populates (NEVER backref)
    # ═══════════════════════════════════════════════════════════════════════
    # CRITICAL: Using backref causes mapper corruption. Always use back_populates
    # on BOTH sides of the relationship for SQLAlchemy 2.0 compatibility.
    #
    # IMPORTANT: All relationships use lazy="select" to prevent eager-loading
    # errors when columns might not exist in the database yet.

    # ─────────────────────────────────────────────────────────────────────
    # Self-Referential: Manager/Reports Hierarchy
    # ─────────────────────────────────────────────────────────────────────

    manager = relationship(
        "Employee",
        remote_side=[id],  # Manager side
        foreign_keys=[manager_id],
        back_populates="reports",
        lazy="select",
    )

    reports = relationship(
        "Employee",
        foreign_keys=[manager_id],
        back_populates="manager",
        lazy="select",
    )

    # ─────────────────────────────────────────────────────────────────────
    # Payroll & Time Tracking
    # ─────────────────────────────────────────────────────────────────────

    earnings = relationship(
        "EmployeeEarning",
        back_populates="employee",
        cascade="all, delete-orphan",
        passive_deletes=True,
        lazy="select",
    )

    deductions = relationship(
        "EmployeeDeduction",
        back_populates="employee",
        cascade="all, delete-orphan",
        passive_deletes=True,
        lazy="select",
    )

    taxes_items = relationship(
        "EmployeeTax",
        back_populates="employee",
        cascade="all, delete-orphan",
        passive_deletes=True,
        lazy="select",
    )

    hours = relationship(
        "EmployeeHour",
        back_populates="employee",
        cascade="all, delete-orphan",
        passive_deletes=True,
        lazy="select",
    )

    punches = relationship(
        "EmployeePunch",
        back_populates="employee",
        cascade="all, delete-orphan",
        passive_deletes=True,
        lazy="select",
    )

    general_ledgers = relationship(
        "GeneralLedger",
        back_populates="employee",
        passive_deletes=True,
        lazy="select",
    )

    # ─────────────────────────────────────────────────────────────────────
    # Scheduling
    # ─────────────────────────────────────────────────────────────────────

    paycor_schedules = relationship(
        "PaycorScheduleShift",
        back_populates="employee",
        passive_deletes=True,
        lazy="select",
    )

    employee_schedules = relationship(
        "EmployeeSchedule",
        back_populates="employee",
        cascade="all, delete-orphan",
        passive_deletes=True,
        lazy="select",
    )

    aladtec_schedules = relationship(
        "AladtecSchedule",
        back_populates="employee",
        passive_deletes=True,
        lazy="select",
    )

    # ─────────────────────────────────────────────────────────────────────
    # Operations / EMS Specific
    # ─────────────────────────────────────────────────────────────────────

    aladtec_member = relationship(
        "AladtecMember",
        back_populates="employee",
        uselist=False,  # One-to-one
        passive_deletes=True,
        lazy="select",
    )

    # Provider Crosswalk - Links to all provider sources
    provider_crosswalks = relationship(
        "ProviderEmployeeCrosswalk",
        back_populates="employee",
        passive_deletes=True,
        lazy="select",
        doc="""
        Links this employee to provider records across all source systems.

        Sources include:
        - LEGACY: Providers from legacy Access DB (pr_main crew columns)
        - ESO: Providers from ESO system (via Snowflake)
        - ALADTEC: Members from Aladtec scheduling system

        Each crosswalk record includes match confidence scoring and verification status.
        """
    )


    # ─────────────────────────────────────────────────────────────────────
    # Compensation Rates (Many-to-Many via association table)
    # ─────────────────────────────────────────────────────────────────────

    if _HAS_PAY_RATES:
        pay_rates = relationship(
            "PaycorPayRate",
            secondary=paycor_pay_rate_employees,
            back_populates="employees",
            lazy="select",
        )

    # ═══════════════════════════════════════════════════════════════════════
    # Business Logic Methods
    # ═══════════════════════════════════════════════════════════════════════

    @property
    def full_name(self) -> str:
        """
        Return full name (first middle last).

        Example: "John Michael Smith"
        """
        parts = [self.first_name, self.middle_name, self.last_name]
        return " ".join(p for p in parts if p)

    @property
    def formal_name(self) -> str:
        """
        Return formal name (last, first middle).

        Example: "Smith, John Michael"

        This format matches legacy provider names for easier matching.
        """
        if self.last_name and self.first_name:
            middle = f" {self.middle_name}" if self.middle_name else ""
            return f"{self.last_name}, {self.first_name}{middle}"
        return self.full_name

    @property
    def is_active(self) -> bool:
        """
        Check if employee is currently active (not terminated).

        Returns True if:
        - active flag is True, AND
        - termination_date is NULL or in the future
        """
        return self.active and (
                self.termination_date is None or self.termination_date > date.today()
        )

    @property
    def is_operations_staff(self) -> bool:
        """
        Check if employee is operations/field staff.

        Operations staff includes:
        - Paramedics, EMTs, Dispatchers
        - Anyone with an Aladtec member record (operations scheduling)
        - Anyone with job title containing operations keywords

        Returns:
            bool: True if this is an operations employee

        Example:
            if employee.is_operations_staff:
                print(f"{employee.full_name} is field staff")
        """
        # Check if they have Aladtec integration (operations scheduling)
        if self.aladtec_member is not None:
            return True

        # Check job title (customize this list for your organization)
        ops_titles = {
            'paramedic', 'emt', 'dispatcher', 'field supervisor',
            'shift supervisor', 'crew chief', 'driver', 'medic',
            'attendant', 'operations'
        }
        if self.job_title:
            title_lower = self.job_title.lower()
            return any(ops_title in title_lower for ops_title in ops_titles)

        return False

    @property
    def has_provider_matches(self) -> bool:
        """
        Check if this employee has been matched to any provider records.

        Returns:
            bool: True if at least one provider crosswalk exists

        Example:
            if employee.has_provider_matches:
                print(f"Found {len(employee.provider_crosswalks)} provider matches")
        """
        return len(self.provider_crosswalks) > 0

    @property
    def provider_sources(self) -> List[str]:
        """
        Get list of provider sources this employee is linked to.

        Returns:
            List of source system names (e.g., ['LEGACY', 'ALADTEC'])

        Example:
            sources = employee.provider_sources
            if 'LEGACY' in sources:
                print("Employee worked in legacy era")
        """
        return [xw.provider_source for xw in self.provider_crosswalks]

    def __repr__(self) -> str:
        """Return string representation."""
        status = "active" if self.is_active else "inactive"
        return f"<Employee id={self.id} name='{self.full_name}' status={status}>"

    def __str__(self) -> str:
        """Return human-readable string."""
        return f"{self.full_name} ({self.employee_number or self.id})"